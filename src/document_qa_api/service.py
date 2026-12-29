"""Service layer: validation, persistence, index lifecycle, ask metrics."""
from __future__ import annotations

import json
import re
import threading

from .config import Config
from .errors import NotFoundError, ValidationError
from .index import TfidfIndex
from .logging_conf import get_logger
from .seed import SEED_DOCUMENTS
from .storage import DocumentRepository

_DOC_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class DocumentQAService:
    def __init__(self, config=None, repository=None):
        self.config = config or Config()
        self.log = get_logger(level=self.config.log_level)
        self.repository = repository  # None = in-memory only (tests, demo)
        self.index = TfidfIndex()
        self.documents = {}
        self._meta = {}
        self._lock = threading.RLock()
        self._asks = 0
        self._hits = 0
        if self.repository is not None:
            for doc in self.repository.all():
                self._meta[doc["doc_id"]] = (doc["title"], doc["tags"])
                self._index(doc["doc_id"], doc["text"], doc["title"])

    @classmethod
    def from_config(cls, config):
        return cls(config, repository=DocumentRepository(config.db_path))

    def _index(self, doc_id, text, title=""):
        self.documents[doc_id] = text
        return self.index.add_document(
            doc_id, text, max_words=self.config.chunk_words,
            overlap_words=self.config.chunk_overlap, title=title)

    def ingest(self, doc_id, text, title="", tags=()):
        if not isinstance(doc_id, str) or not _DOC_ID.match(doc_id or ""):
            raise ValidationError(
                "doc_id must be 1-128 chars of letters, digits, '.', '_' or '-'")
        if not isinstance(text, str) or not text.strip():
            raise ValidationError("non-empty text is required")
        if len(text) > self.config.max_doc_chars:
            raise ValidationError(
                f"text exceeds {self.config.max_doc_chars} characters")
        if tags is None:
            tags = ()
        if not isinstance(tags, (list, tuple)) or \
                not all(isinstance(t, str) for t in tags):
            raise ValidationError("tags must be a list of strings")
        with self._lock:
            created = True
            if self.repository is not None:
                created = self.repository.upsert(doc_id, text, title or "", tags)
            else:
                created = doc_id not in self.documents
            self._meta[doc_id] = (title or "", list(tags))
            chunks = self._index(doc_id, text, title or "")
        self.log.info("ingested", extra={"doc_id": doc_id, "chunks": chunks})
        return {"doc_id": doc_id, "chunks_added": chunks, "created": created}

    def ingest_bulk(self, documents):
        if not isinstance(documents, list) or not documents:
            raise ValidationError("documents must be a non-empty list")
        results, errors = [], []
        for i, doc in enumerate(documents):
            if not isinstance(doc, dict):
                errors.append({"index": i, "error": "document must be an object"})
                continue
            try:
                results.append(self.ingest(doc.get("doc_id", ""), doc.get("text", ""),
                                           doc.get("title", ""), doc.get("tags", ())))
            except ValidationError as exc:
                errors.append({"index": i, "error": str(exc)})
        return {"ingested": len(results), "results": results, "errors": errors}

    def ask(self, question, top_k=3, min_score=0.0):
        if not isinstance(question, str) or not question.strip():
            raise ValidationError("question is required")
        if not isinstance(top_k, int) or isinstance(top_k, bool) \
                or not (1 <= top_k <= 20):
            raise ValidationError("top_k must be an integer between 1 and 20")
        if not isinstance(min_score, (int, float)) or not (0 <= min_score < 1):
            raise ValidationError("min_score must be between 0 and 1")
        with self._lock:
            hits = self.index.search(question, top_k=top_k, min_score=float(min_score))
            self._asks += 1
            self._hits += bool(hits)
        passages = [{"citation": f"[doc:{h.chunk.doc_id}#{h.chunk.chunk_index}]",
                     "doc_id": h.chunk.doc_id, "title": h.chunk.title,
                     "score": h.score, "text": h.chunk.text} for h in hits]
        return {"question": question, "found": bool(passages),
                "answer": passages[0]["text"] if passages else
                          "No passage in the documents matches that question.",
                "passages": passages}

    def list_documents(self, limit=50, offset=0, query=None, tag=None):
        if self.repository is not None:
            page = self.repository.list(limit, offset, query, tag)
            page["items"] = [{k: v for k, v in d.items() if k != "text"} |
                             {"chars": len(d["text"])} for d in page["items"]]
            return page
        rows = [{"doc_id": d, "chars": len(t),
                 "title": self._meta.get(d, ("", []))[0],
                 "tags": self._meta.get(d, ("", []))[1]}
                for d, t in sorted(self.documents.items())
                if (query is None or query.lower() in d.lower()
                    or query.lower() in t.lower())
                and (tag is None or tag in self._meta.get(d, ("", []))[1])]
        return {"items": rows[offset:offset + limit], "total": len(rows),
                "limit": limit, "offset": offset}

    def get_document(self, doc_id):
        if self.repository is not None:
            doc = self.repository.get(doc_id)
            if doc is None:
                raise NotFoundError(f"unknown document: {doc_id}")
            return doc
        if doc_id not in self.documents:
            raise NotFoundError(f"unknown document: {doc_id}")
        title, tags = self._meta.get(doc_id, ("", []))
        return {"doc_id": doc_id, "title": title, "tags": tags,
                "text": self.documents[doc_id]}

    def delete_document(self, doc_id):
        with self._lock:
            existed = self.documents.pop(doc_id, None) is not None
            self._meta.pop(doc_id, None)
            chunks = self.index.remove_document(doc_id)
            if self.repository is not None:
                existed = self.repository.delete(doc_id) or existed
        if not existed:
            raise NotFoundError(f"unknown document: {doc_id}")
        return {"doc_id": doc_id, "deleted": True, "chunks_removed": chunks}

    def seed(self):
        out = self.ingest_bulk(SEED_DOCUMENTS)
        out["note"] = "synthetic demo documents"
        return out

    def health(self):
        return {"status": "ok", **self.index.stats()}

    def metrics(self):
        return {**self.index.stats(), "asks": self._asks,
                "asks_with_hits": self._hits,
                "hit_rate": round(self._hits / self._asks, 4) if self._asks else None,
                "persisted": self.repository is not None}

    def close(self):
        if self.repository is not None:
            self.repository.close()


def dumps(payload):
    return json.dumps(payload, indent=2, sort_keys=True, default=str)
