import unittest

from backend.chunker import chunk_text
from backend.keyword_search import build_index, keyword_search, tokenize
from backend.main import _rrf_fuse, _expand_split_boundaries
from backend.llm import (
    _normalize_inline_abbreviations,
    _find_omitted_authority_or_clause,
)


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


class TestBoundaryExpansion(unittest.TestCase):
    def test_expands_prev_and_next_split_chunks(self):
        selected = [
            {
                "document": "doc.pdf",
                "page": 8,
                "chunk_id": 3,
                "text": "forward liability of MoMA. Evaluation is performance based.",
                "rerank_score": 0.97,
            }
        ]
        store = {
            "doc.pdf_page8_chunk2": {
                "document": "doc.pdf",
                "page": 8,
                "chunk_id": 2,
                "text": "Weightage given to unspent balance, pending UCs, carried",
            }
        }
        expanded = _expand_split_boundaries(
            selected,
            question="basis for evaluation",
            fetch_fn=lambda ids: [store[i] for i in ids if i in store],
            rerank_fn=lambda q, cs: [{**c, "rerank_score": 0.91} for c in cs],
        )
        self.assertEqual([c["chunk_id"] for c in expanded], [2, 3])
        self.assertEqual(expanded[0]["rerank_score"], 0.91)

    def test_filters_irrelevant_neighbor_chunks(self):
        selected = [
            {
                "document": "doc.pdf",
                "page": 9,
                "chunk_id": 6,
                "text": "least 33-40% resources. No individual beneficiary projects.",
                "rerank_score": 0.99,
            }
        ]
        store = {
            "doc.pdf_page9_chunk5": {
                "document": "doc.pdf",
                "page": 9,
                "chunk_id": 5,
                "text": "women centric projects",
            }
        }
        expanded = _expand_split_boundaries(
            selected,
            question="Are individual beneficiary projects allowed?",
            fetch_fn=lambda ids: [store[i] for i in ids if i in store],
            rerank_fn=lambda q, cs: [{**c, "rerank_score": 0.14} for c in cs],
        )
        self.assertEqual([c["chunk_id"] for c in expanded], [6])

    def test_skips_low_confidence_chunks(self):
        selected = [
            {
                "document": "doc.pdf",
                "page": 4,
                "chunk_id": 4,
                "text": "received from other ministries",
                "rerank_score": 0.40,
            }
        ]
        called = []
        expanded = _expand_split_boundaries(
            selected,
            fetch_fn=lambda ids: called.extend(ids) or [],
        )
        self.assertEqual(called, [])
        self.assertEqual(len(expanded), 1)


class TestAnswerCompletionHelpers(unittest.TestCase):
    def test_normalize_inline_abbreviations(self):
        context = "Weightage given to unspent balance, pending UCs, projects not completed."
        answer = "Evaluation considers unspent balance, pending Utilisation Certificates (UCs), and projects not completed."
        normalized = _normalize_inline_abbreviations(answer, context)
        self.assertIn("pending UCs (Utilisation Certificates)", normalized)

    def test_find_omitted_slash_authority(self):
        chunks = [
            {
                "document": "doc.pdf",
                "page": 6,
                "chunk_id": 4,
                "text": "The State Level Committee/ Central Government Organisation will have to certify the area.",
                "rerank_score": 0.98,
            }
        ]
        draft = "The State Level Committee (SLC) must certify the area."
        extras = _find_omitted_authority_or_clause(chunks, draft)
        self.assertEqual(len(extras), 1)
        self.assertIn("Central Government Organisation", extras[0])

    def test_find_omitted_paired_requirement_after_prohibition(self):
        chunks = [
            {
                "document": "doc.pdf",
                "page": 9,
                "chunk_id": 6,
                "text": (
                    "2.2.16 As per the revised provisions of the scheme no individual "
                    "beneficiary-oriented projects shall be taken up under PMJVK. "
                    "The projects should be community assets."
                ),
                "rerank_score": 0.99,
            }
        ]
        draft = "No individual beneficiary-oriented projects would be considered under the scheme."
        extras = _find_omitted_authority_or_clause(chunks, draft)
        self.assertEqual(len(extras), 1)
        self.assertIn("community assets", extras[0])


if __name__ == "__main__":
    unittest.main()
