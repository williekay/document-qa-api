"""HTTP API over DocumentQAService, plus the original DocumentQA facade.

Answers are extractive: retrieved passages quoted with citations like
[doc:fees#0]. Nothing is generated, so nothing can be hallucinated.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from .config import Config
from .errors import DocumentQAError, ValidationError
from .service import DocumentQAService


def _int_param(query, name, default):
    raw = query.get(name, [None])[0]
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationError(f"{name} must be an integer") from exc


class DocumentQA:
    """Back-compatible facade: DocumentQA().handle(method, path, body)."""

    def __init__(self, service=None):
        self.service = service or DocumentQAService()

    @property
    def index(self):
        return self.service.index

    @property
    def documents(self):
        return self.service.documents

    def ingest(self, doc_id, text, title="", tags=()):
        try:
            return self.service.ingest(doc_id, text, title, tags)["chunks_added"]
        except ValidationError as exc:
            raise ValueError(str(exc)) from exc

    def ask(self, question, top_k=3, min_score=0.0):
        return self.service.ask(question, top_k=top_k, min_score=min_score)

    def handle(self, method, path, body=None):
        split = urlsplit(path)
        return self._route(method, split.path, parse_qs(split.query), body or {})

    def _route(self, method, path, query, body):
        svc = self.service
        try:
            if method == "GET" and path == "/health":
                return 200, svc.health()
            if method == "GET" and path == "/metrics":
                return 200, svc.metrics()
            if method == "GET" and path == "/documents":
                return 200, svc.list_documents(
                    _int_param(query, "limit", 50), _int_param(query, "offset", 0),
                    query.get("q", [None])[0], query.get("tag", [None])[0])
            if method == "POST" and path == "/documents":
                result = svc.ingest(body.get("doc_id", ""), body.get("text", ""),
                                    body.get("title", ""), body.get("tags", ()))
                return (201 if result["created"] else 200), result
            if method == "POST" and path == "/documents/bulk":
                return 200, svc.ingest_bulk(body.get("documents"))
            if method == "POST" and path == "/seed":
                return 200, svc.seed()
            if path.startswith("/documents/"):
                doc_id = unquote(path[len("/documents/"):])
                if method == "GET":
                    return 200, svc.get_document(doc_id)
                if method == "DELETE":
                    return 200, svc.delete_document(doc_id)
            if method == "POST" and path == "/ask":
                top_k = body.get("top_k", 3)
                if not isinstance(top_k, int):
                    raise ValidationError("top_k must be an integer")
                return 200, svc.ask(body.get("question", ""), top_k=top_k,
                                    min_score=body.get("min_score", 0.0))
            return 404, {"error": f"no route for {method} {path}", "code": "not_found"}
        except DocumentQAError as exc:
            return exc.status, {"error": str(exc), "code": exc.code}


def serve(host="127.0.0.1", port=8090, service=None):  # pragma: no cover
    qa = DocumentQA(service or DocumentQAService.from_config(Config.from_env()))

    class Handler(BaseHTTPRequestHandler):
        def _reply(self, method):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                body = json.loads(raw or b"{}")
            except json.JSONDecodeError:
                body = {}
            status, payload = qa.handle(method, self.path, body)
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._reply("GET")

        def do_POST(self):
            self._reply("POST")

        def do_DELETE(self):
            self._reply("DELETE")

        def log_message(self, *args):
            pass

    print(f"listening on http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
