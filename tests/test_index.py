import unittest
from document_qa_api.index import TfidfIndex, chunk_text, tokenize

class TestChunking(unittest.TestCase):
    def test_short_text_one_chunk(self):
        self.assertEqual(chunk_text("one two three"), ["one two three"])
    def test_overlap_windows(self):
        text = " ".join(f"w{i}" for i in range(25))
        chunks = chunk_text(text, max_words=10, overlap_words=2)
        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(len(c.split()) <= 10 for c in chunks))
    def test_empty_and_bad_params(self):
        self.assertEqual(chunk_text("   "), [])
        with self.assertRaises(ValueError):
            chunk_text("a b c", max_words=5, overlap_words=5)
    def test_tokenize_drops_stopwords(self):
        self.assertEqual(tokenize("What is the warranty?"), ["warranty"])

class TestIndex(unittest.TestCase):
    def setUp(self):
        self.idx = TfidfIndex()
        self.idx.add_document("fees", "care plan costs 250 dollars per month hosting support")
        self.idx.add_document("booking", "customers book appointments online reminder emails calendar")
    def test_search_ranks_relevant_doc_first(self):
        hits = self.idx.search("book appointments online")
        self.assertEqual(hits[0].chunk.doc_id, "booking")
        self.assertGreater(hits[0].score, 0)
    def test_search_no_match_returns_empty(self):
        self.assertEqual(self.idx.search("quantum bananas"), [])
    def test_top_k_respected(self):
        self.assertLessEqual(len(self.idx.search("care booking", top_k=1)), 1)

if __name__ == "__main__":
    unittest.main()
