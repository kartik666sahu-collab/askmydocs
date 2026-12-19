import unittest
from unittest.mock import patch

from backend.chunker import chunk_text
from backend.keyword_search import build_index, keyword_search, tokenize
from backend.main import _rrf_fuse, _expand_split_boundaries, ask_question
from backend.vector_store import delete_document
from backend.pdf_processor import _fix_zapf_rupee_symbol
from backend.llm import (
    NOT_FOUND_ANSWER,
    generate_answer,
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


class TestInvalidQuestionSourceSuppression(unittest.TestCase):
    def test_empty_chunks_returns_not_found(self):
        self.assertEqual(generate_answer("Any question?", []), NOT_FOUND_ANSWER)

    def test_punctuation_only_question_returns_no_sources(self):
        result = ask_question("???")
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["chunks"], [])

    @patch("backend.main.generate_answer", return_value=NOT_FOUND_ANSWER)
    @patch("backend.main.rerank_chunks")
    @patch("backend.main.keyword_search")
    @patch("backend.main.search_documents")
    @patch("backend.main.generate_embeddings", return_value=[[0.1, 0.2]])
    def test_unanswerable_question_clears_sources_and_chunks(
        self,
        _mock_embed,
        mock_search,
        mock_kw,
        mock_rerank,
        _mock_answer,
    ):
        sample_chunk = {
            "document": "doc.pdf",
            "page": 3,
            "chunk_id": 1,
            "text": "Unrelated policy details.",
            "rerank_score": 0.9,
        }
        mock_search.return_value = {
            "documents": [[sample_chunk["text"]]],
            "metadatas": [[{"document": "doc.pdf", "page": 3, "chunk_id": 1}]],
        }
        mock_kw.return_value = [sample_chunk]
        mock_rerank.return_value = [sample_chunk]

        result = ask_question("What was the budget for 2026-27?")
        self.assertEqual(result["answer"], NOT_FOUND_ANSWER)
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["chunks"], [])


class TestPdfRupeeNormalization(unittest.TestCase):
    def test_replaces_zapf_dingbats_rupee_placeholder_before_amount(self):
        class FakePage:
            def get_fonts(self):
                return [(2, "n/a", "Type1", "Helvetica", "F1", "WinAnsiEncoding", 0),
                        (5, "n/a", "Type1", "ZapfDingbats", "F3", "", 0)]

            def get_text(self, mode="text"):
                return {
                    "blocks": [{
                        "lines": [{
                            "spans": [
                                {"font": "Helvetica", "text": "Support of "},
                                {"font": "ZapfDingbats", "text": "I"},
                                {"font": "Helvetica", "text": "12,000."},
                            ]
                        }]
                    }]
                }

        normalized = _fix_zapf_rupee_symbol(
            FakePage(),
            "Support of I12,000. Section I describes eligibility.",
        )
        self.assertEqual(
            normalized,
            "Support of ₹12,000. Section I describes eligibility.",
        )

    def test_skips_pages_without_zapf_dingbats(self):
        class FakeNormalPage:
            def get_fonts(self):
                return [(2, "n/a", "Type1", "Helvetica", "F1", "WinAnsiEncoding", 0)]

        text = "Option I12,000 should remain unchanged without ZapfDingbats."
        self.assertEqual(_fix_zapf_rupee_symbol(FakeNormalPage(), text), text)


class TestVectorStoreDelete(unittest.TestCase):
    @patch("backend.vector_store.collection")
    def test_delete_document_removes_matching_ids_and_returns_count(self, mock_collection):
        mock_collection.get.return_value = {"ids": ["doc.pdf_page1_chunk1", "doc.pdf_page2_chunk1"]}
        deleted = delete_document("doc.pdf")
        self.assertEqual(deleted, 2)
        mock_collection.get.assert_called_once_with(where={"document": "doc.pdf"}, include=[])
        mock_collection.delete.assert_called_once_with(ids=["doc.pdf_page1_chunk1", "doc.pdf_page2_chunk1"])

    @patch("backend.vector_store.collection")
    def test_delete_document_returns_zero_when_missing(self, mock_collection):
        mock_collection.get.return_value = {"ids": []}
        deleted = delete_document("missing.pdf")
        self.assertEqual(deleted, 0)
        mock_collection.delete.assert_not_called()


if __name__ == "__main__":
    unittest.main()
