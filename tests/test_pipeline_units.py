import unittest

from backend.chunker import chunk_text
from backend.keyword_search import build_index, keyword_search, tokenize
from backend.main import _rrf_fuse


class TestChunker(unittest.TestCase):
    def test_chunks_do_not_split_words(self):
        text = " ".join(f"word{i}" for i in range(120))
        chunks = chunk_text(text, chunk_size=100, overlap=20)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            for token in chunk.split():
                self.assertTrue(token.startswith("word"))

    def test_invalid_params_raise(self):
        with self.assertRaises(ValueError):
            chunk_text("abc", chunk_size=0, overlap=0)
        with self.assertRaises(ValueError):
            chunk_text("abc", chunk_size=10, overlap=10)


class TestKeywordSearch(unittest.TestCase):
    def test_tokenize_preserves_percentages_and_sections(self):
        tokens = tokenize("Para 1.2.10: At least 33-40% and 60(Centre):40(State).")
        self.assertIn("1.2.10", tokens)
        self.assertIn("33-40%", tokens)
        self.assertIn("60", tokens)
        self.assertIn("centre", tokens)
        self.assertIn("40", tokens)
        self.assertIn("state", tokens)

    def test_build_index_and_search(self):
        sample_chunks = [
            {"document": "doc.pdf", "page": 1, "chunk_id": 1, "text": "Unrelated topic on agriculture."},
            {"document": "doc.pdf", "page": 2, "chunk_id": 1, "text": "33-40% earmarked for women/girl-centric projects."},
            {"document": "doc.pdf", "page": 3, "chunk_id": 1, "text": "Financial management and procurement guidelines."},
            {"document": "doc.pdf", "page": 4, "chunk_id": 1, "text": "Monitoring and evaluation framework for states."},
        ]
        build_index(sample_chunks)
        results = keyword_search("women 33-40%", n_results=1)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["page"], 2)


class TestRRFFusion(unittest.TestCase):
    def test_rrf_combines_and_deduplicates(self):
        dense = {
            "documents": [["chunk A", "chunk B"]],
            "metadatas": [[
                {"document": "d.pdf", "page": 1, "chunk_id": 1},
                {"document": "d.pdf", "page": 2, "chunk_id": 1},
            ]],
        }
        bm25 = [
            {"document": "d.pdf", "page": 2, "chunk_id": 1, "text": "chunk B"},
            {"document": "d.pdf", "page": 3, "chunk_id": 1, "text": "chunk C"},
        ]
        fused = _rrf_fuse(dense, bm25, k=60)
        self.assertEqual(len(fused), 3)
        # chunk B appears in both dense (#2) and bm25 (#1), so it should win RRF.
        self.assertEqual(fused[0]["page"], 2)


if __name__ == "__main__":
    unittest.main()
