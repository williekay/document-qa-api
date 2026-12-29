import io, json, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path
from document_qa_api.api import DocumentQA
from document_qa_api.cli import main as cli_main
from document_qa_api.service import DocumentQAService

class ApiDepthTests(unittest.TestCase):
    def setUp(self):
        self.qa = DocumentQA()
        self.qa.handle("POST", "/seed")
    def test_list_filter_paginate(self):
        status, page = self.qa.handle("GET", "/documents?limit=2&offset=0")
        self.assertEqual((status, page["total"], len(page["items"])), (200, 6, 2))
        _, page = self.qa.handle("GET", "/documents?tag=support")
        self.assertEqual(page["total"], 2)
        _, page = self.qa.handle("GET", "/documents?q=backup")
        self.assertEqual(page["total"], 1)
        self.assertEqual(self.qa.handle("GET", "/documents?limit=x")[0], 400)
    def test_get_and_delete_document(self):
        status, doc = self.qa.handle("GET", "/documents/fees")
        self.assertEqual(status, 200); self.assertIn("2800", doc["text"])
        self.assertEqual(self.qa.handle("DELETE", "/documents/fees")[0], 200)
        self.assertEqual(self.qa.handle("GET", "/documents/fees")[0], 404)
        self.assertEqual(self.qa.handle("DELETE", "/documents/fees")[0], 404)
    def test_reingest_returns_200_not_201(self):
        body = {"doc_id": "fees", "text": "updated fees text here"}
        self.assertEqual(self.qa.handle("POST", "/documents", body)[0], 200)
        body = {"doc_id": "new-doc", "text": "brand new document text"}
        self.assertEqual(self.qa.handle("POST", "/documents", body)[0], 201)
    def test_bulk_endpoint(self):
        status, out = self.qa.handle("POST", "/documents/bulk", {"documents": [
            {"doc_id": "x1", "text": "first extra document"},
            {"doc_id": "", "text": "bad"}]})
        self.assertEqual((status, out["ingested"], len(out["errors"])), (200, 1, 1))
    def test_metrics_endpoint(self):
        self.qa.handle("POST", "/ask", {"question": "care plan cost"})
        _, metrics = self.qa.handle("GET", "/metrics")
        self.assertEqual(metrics["documents"], 6)
        self.assertEqual(metrics["asks"], 1)
    def test_ask_min_score_and_bad_top_k(self):
        _, out = self.qa.handle("POST", "/ask",
                                {"question": "care plan", "min_score": 0.99})
        self.assertFalse(out["found"])
        self.assertEqual(self.qa.handle("POST", "/ask",
                                        {"question": "x", "top_k": "3"})[0], 400)

class CliTests(unittest.TestCase):
    def setUp(self): self.svc = DocumentQAService()
    def run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(argv, service=self.svc)
        return rc, buf.getvalue()
    def test_seed_ask_list_stats_flow(self):
        rc, out = self.run_cli(["seed"])
        self.assertEqual(rc, 0); self.assertEqual(json.loads(out)["ingested"], 6)
        rc, out = self.run_cli(["ask", "How much does the care plan cost per month?"])
        self.assertTrue(json.loads(out)["found"])
        rc, out = self.run_cli(["list", "--tag", "pricing"])
        self.assertEqual(json.loads(out)["total"], 1)
        rc, out = self.run_cli(["stats"])
        self.assertEqual(json.loads(out)["documents"], 6)
    def test_ingest_file_show_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.txt"
            path.write_text("Refunds are issued within fourteen business days.")
            rc, _ = self.run_cli(["ingest", "refunds", str(path), "--tag", "policy"])
            self.assertEqual(rc, 0)
        rc, out = self.run_cli(["show", "refunds"])
        self.assertIn("fourteen", json.loads(out)["text"])
        rc, _ = self.run_cli(["delete", "refunds"])
        self.assertEqual(rc, 0)
        rc, _ = self.run_cli(["show", "refunds"])
        self.assertEqual(rc, 2)
    def test_ingest_missing_file_errors(self):
        rc, _ = self.run_cli(["ingest", "x", "/nonexistent/file.txt"])
        self.assertEqual(rc, 2)
