"""Chunking + TF-IDF index built on the standard library only."""
import math, re
from collections import Counter
from dataclasses import dataclass

STOPWORDS = set("the a an and or of to in is are was were be it its this that "
                "with for on as at by from has have had what how when where who why".split())

def tokenize(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower())
            if w not in STOPWORDS and len(w) > 2]

def chunk_text(text, max_words=60, overlap_words=10):
    """Split text into overlapping word windows."""
    words = text.split()
    if not words:
        return []
    if max_words <= overlap_words:
        raise ValueError("max_words must exceed overlap_words")
    chunks, start = [], 0
    while start < len(words):
        chunks.append(" ".join(words[start:start + max_words]))
        if start + max_words >= len(words):
            break
        start += max_words - overlap_words
    return chunks

@dataclass(frozen=True)
class Chunk:
    doc_id: str
    chunk_index: int
    text: str
    title: str = ""

@dataclass
class SearchHit:
    chunk: Chunk
    score: float

class TfidfIndex:
    def __init__(self):
        self.chunks = []
        self._tf = []        # per-chunk term frequencies
        self._idf = {}
        self._norms = []

    def add_document(self, doc_id, text, max_words=60, overlap_words=10, title=""):
        """Add or replace a document. Re-ingesting an id replaces its chunks
        instead of duplicating them in the index."""
        self.remove_document(doc_id)
        added = 0
        for i, piece in enumerate(chunk_text(text, max_words, overlap_words)):
            self.chunks.append(Chunk(doc_id, i, piece, title))
            self._tf.append(Counter(tokenize(piece)))
            added += 1
        self._rebuild()
        return added

    def remove_document(self, doc_id):
        keep = [(c, tf) for c, tf in zip(self.chunks, self._tf)
                if c.doc_id != doc_id]
        removed = len(self.chunks) - len(keep)
        if removed:
            self.chunks = [c for c, _ in keep]
            self._tf = [tf for _, tf in keep]
            self._rebuild()
        return removed

    def document_ids(self):
        return sorted({c.doc_id for c in self.chunks})

    def stats(self):
        return {"documents": len(self.document_ids()),
                "chunks": len(self.chunks),
                "vocabulary": len(self._idf)}

    def _rebuild(self):
        n = len(self.chunks)
        df = Counter()
        for tf in self._tf:
            df.update(tf.keys())
        self._idf = {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}
        self._norms = []
        for tf in self._tf:
            self._norms.append(math.sqrt(sum(
                (count * self._idf[t]) ** 2 for t, count in tf.items())) or 1.0)

    def search(self, query, top_k=3, min_score=0.0):
        q_tf = Counter(tokenize(query))
        if not q_tf or not self.chunks:
            return []
        q_vec = {t: c * self._idf.get(t, 0.0) for t, c in q_tf.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
        hits = []
        for chunk, tf, norm in zip(self.chunks, self._tf, self._norms):
            dot = sum(q_vec[t] * tf.get(t, 0) * self._idf.get(t, 0.0) for t in q_vec)
            score = dot / (q_norm * norm)
            if score > min_score:
                hits.append(SearchHit(chunk, round(score, 4)))
        return sorted(hits, key=lambda h: -h.score)[:top_k]
