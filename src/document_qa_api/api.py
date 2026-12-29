"""API layer: a plain handle(method, path, body) -> (status, dict) core that
tests can call offline, plus an http.server adapter for real use.

Answers are extractive: the API returns the retrieved passages themselves with
citations like [doc:fees#0]. It never generates text, so it cannot hallucinate
an answer that is not in the documents. If nothing matches, it says so.
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from .index import TfidfIndex

class DocumentQA:
    def __init__(self):
        self.index = TfidfIndex()
        self.documents = {}

    def ingest(self, doc_id, text):
        if not doc_id or not text or not text.strip():
            raise ValueError("doc_id and non-empty text are required")
        self.documents[doc_id] = text
        return self.index.add_document(doc_id, text)

    def ask(self, question, top_k=3):
        hits = self.index.search(question, top_k=top_k)
        passages = [{"citation": f"[doc:{h.chunk.doc_id}#{h.chunk.chunk_index}]",
                     "doc_id": h.chunk.doc_id, "score": h.score,
                     "text": h.chunk.text} for h in hits]
        return {"question": question, "found": bool(passages),
                "answer": passages[0]["text"] if passages else
                          "No passage in the documents matches that question.",
                "passages": passages}

    def handle(self, method, path, body=None):
        """Offline-testable request handler. Returns (status, dict)."""
        body = body or {}
        if method == "GET" and path == "/health":
            return 200, {"status": "ok", "documents": len(self.documents),
                         "chunks": len(self.index.chunks)}
        if method == "POST" and path == "/documents":
            try:
                n = self.ingest(body.get("doc_id", ""), body.get("text", ""))
            except ValueError as exc:
                return 400, {"error": str(exc)}
            return 201, {"doc_id": body["doc_id"], "chunks_added": n}
        if method == "POST" and path == "/ask":
            question = body.get("question", "")
            if not question.strip():
                return 400, {"error": "question is required"}
            return 200, self.ask(question, top_k=int(body.get("top_k", 3)))
        return 404, {"error": f"no route for {method} {path}"}

def serve(host="127.0.0.1", port=8090):  # pragma: no cover - manual run
    qa = DocumentQA()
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
        def do_GET(self): self._reply("GET")
        def do_POST(self): self._reply("POST")
        def log_message(self, *args): pass
    print(f"listening on http://{host}:{port}")
    HTTPServer((host, port), Handler).serve_forever()
