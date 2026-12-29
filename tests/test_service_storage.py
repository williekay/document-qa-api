import pathlib, tempfile, unittest
from document_qa_api.config import Config
from document_qa_api.errors import ConfigError, NotFoundError, ValidationError
from document_qa_api.index import TfidfIndex
from document_qa_api.service import DocumentQAService
from document_qa_api.storage import DocumentRepository

class IndexDepthTests(unittest.TestCase):
    def test_reingest_replaces_chunks(self):
        idx = TfidfIndex()
        idx.add_document("a", "alpha beta gamma")
        idx.add_document("a", "delta epsilon zeta")
        self.assertEqual(len(idx.chunks), 1)
        self.assertEqual(idx.search("alpha"), [])
        self.assertTrue(idx.search("delta"))
    def test_remove_and_stats(self):
        idx = TfidfIndex()
        idx.add_document("a", "alpha beta"); idx.add_document("b", "gamma delta")
        self.assertEqual(idx.remove_document("a"), 1)
        self.assertEqual(idx.document_ids(), ["b"])
        self.assertEqual(idx.stats()["documents"], 1)
        self.assertEqual(idx.remove_document("missing"), 0)
    def test_min_score_filters_weak_hits(self):
        idx = TfidfIndex()
        idx.add_document("a", "care plan hosting support backups ssl monitoring")
        self.assertTrue(idx.search("care plan"))
        self.assertEqual(idx.search("care plan", min_score=0.99), [])

class ServiceTests(unittest.TestCase):
    def setUp(self): self.svc = DocumentQAService()
    def test_validation_rules(self):
        for doc_id, text in [("", "x"), ("bad id!", "x"), ("ok", "  "),
                             ("ok", "x" * 200_001)]:
            with self.assertRaises(ValidationError):
                self.svc.ingest(doc_id, text)
        with self.assertRaises(ValidationError):
            self.svc.ingest("ok", "text", tags="notalist")
    def test_ask_validation(self):
        with self.assertRaises(ValidationError): self.svc.ask("")
        with self.assertRaises(ValidationError): self.svc.ask("q", top_k=0)
        with self.assertRaises(ValidationError): self.svc.ask("q", top_k=True)
        with self.assertRaises(ValidationError): self.svc.ask("q", min_score=1.5)
    def test_bulk_partial_failure_reported(self):
        out = self.svc.ingest_bulk([
            {"doc_id": "a", "text": "alpha beta gamma"},
            {"doc_id": "", "text": "x"},
            "not-an-object"])
        self.assertEqual(out["ingested"], 1)
        self.assertEqual(len(out["errors"]), 2)
    def test_bulk_requires_list(self):
        with self.assertRaises(ValidationError): self.svc.ingest_bulk([])
        with self.assertRaises(ValidationError): self.svc.ingest_bulk(None)
    def test_seed_and_metrics(self):
        out = self.svc.seed()
        self.assertEqual(out["ingested"], 6)
        self.assertIn("synthetic", out["note"])
        self.svc.ask("care plan cost month")
        self.svc.ask("quantum bananas")
        m = self.svc.metrics()
        self.assertEqual((m["asks"], m["asks_with_hits"]), (2, 1))
        self.assertEqual(m["hit_rate"], 0.5)
    def test_delete_and_not_found(self):
        self.svc.ingest("a", "alpha beta gamma")
        self.assertTrue(self.svc.delete_document("a")["deleted"])
        with self.assertRaises(NotFoundError): self.svc.delete_document("a")
        with self.assertRaises(NotFoundError): self.svc.get_document("a")

class StorageTests(unittest.TestCase):
    def test_persistence_across_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(db_path=pathlib.Path(tmp) / "docs.sqlite3")
            svc = DocumentQAService.from_config(cfg)
            svc.seed(); svc.close()
            reopened = DocumentQAService.from_config(cfg)
            try:
                self.assertEqual(reopened.health()["documents"], 6)
                answer = reopened.ask("daily backups ssl hosting")
                self.assertEqual(answer["passages"][0]["doc_id"], "hosting")
            finally:
                reopened.close()
    def test_repository_list_filter_paginate(self):
        repo = DocumentRepository(":memory:")
        repo.upsert("a", "alpha text", "Alpha", ["pricing"])
        repo.upsert("b", "beta text", "Beta", ["support"])
        repo.upsert("c", "gamma alpha", "Gamma", ["pricing"])
        self.assertEqual(repo.list()["total"], 3)
        self.assertEqual(repo.list(query="alpha")["total"], 2)
        self.assertEqual(repo.list(tag="pricing")["total"], 2)
        self.assertEqual(len(repo.list(limit=1, offset=1)["items"]), 1)
        self.assertFalse(repo.upsert("a", "new text"))  # update, not create
        self.assertTrue(repo.delete("a"))
        self.assertFalse(repo.delete("a"))
        with self.assertRaises(ValidationError): repo.list(limit=0)
        repo.close()
    def test_config_validation(self):
        self.assertEqual(Config.from_env({"DOCQA_PORT": "9001"}).port, 9001)
        with self.assertRaises(ConfigError): Config.from_env({"DOCQA_PORT": "x"})
        with self.assertRaises(ConfigError):
            Config.from_env({"DOCQA_CHUNK_WORDS": "5", "DOCQA_CHUNK_OVERLAP": "5"})
