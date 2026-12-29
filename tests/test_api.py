import unittest
from document_qa_api.api import DocumentQA

class TestApi(unittest.TestCase):
    def setUp(self):
        self.qa = DocumentQA()
        self.qa.handle("POST", "/documents",
                       {"doc_id": "fees", "text": "The care plan costs 250 dollars per month."})
    def test_health(self):
        status, payload = self.qa.handle("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["documents"], 1)
    def test_ingest_validation(self):
        self.assertEqual(self.qa.handle("POST", "/documents", {"doc_id": "", "text": "x"})[0], 400)
        self.assertEqual(self.qa.handle("POST", "/documents", {"doc_id": "a", "text": " "})[0], 400)
    def test_ask_returns_cited_extractive_passage(self):
        status, payload = self.qa.handle("POST", "/ask", {"question": "care plan cost month"})
        self.assertEqual(status, 200)
        self.assertTrue(payload["found"])
        self.assertEqual(payload["passages"][0]["citation"], "[doc:fees#0]")
        self.assertIn("250 dollars", payload["answer"])
    def test_ask_no_match_says_so(self):
        status, payload = self.qa.handle("POST", "/ask", {"question": "quantum bananas"})
        self.assertEqual(status, 200)
        self.assertFalse(payload["found"])
    def test_ask_requires_question_and_unknown_route_404(self):
        self.assertEqual(self.qa.handle("POST", "/ask", {})[0], 400)
        self.assertEqual(self.qa.handle("GET", "/nope")[0], 404)

if __name__ == "__main__":
    unittest.main()
