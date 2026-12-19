import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf
from fastapi.testclient import TestClient

import api
from backend.llm import NOT_FOUND_ANSWER


def _make_pdf_bytes(text=None):
    """Build a minimal in-memory PDF using PyMuPDF."""
    with pymupdf.open() as doc:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
        return doc.tobytes()


class TestApiWorkflow(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    @patch(
        "api.get_documents_summary",
        return_value=[
            {"filename": "sample.pdf", "chunk_count": 4},
            {"filename": "guide.pdf", "chunk_count": 12},
        ],
    )
    def test_list_documents_returns_filename_and_chunk_counts(self, _mock_summary):
        response = self.client.get("/documents")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total_documents"], 2)
        self.assertEqual(payload["total_chunks"], 16)
        self.assertEqual(
            payload["documents"],
            [
                {"filename": "sample.pdf", "chunk_count": 4},
                {"filename": "guide.pdf", "chunk_count": 12},
            ],
        )

    def test_upload_rejects_non_pdf_extension(self):
        response = self.client.post(
            "/upload",
            files={"file": ("notes.txt", b"hello world", "text/plain")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Only PDF files are allowed.")

    def test_upload_rejects_empty_file(self):
        response = self.client.post(
            "/upload",
            files={"file": ("empty.pdf", b"", "application/pdf")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Uploaded file is empty.")

    def test_upload_rejects_fake_pdf_header(self):
        response = self.client.post(
            "/upload",
            files={"file": ("fake.pdf", b"plain text pretending to be pdf", "application/pdf")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid PDF file", response.json()["detail"])

    def test_upload_rejects_corrupted_pdf_bytes(self):
        response = self.client.post(
            "/upload",
            files={"file": ("corrupt.pdf", b"%PDF-1.4\ncorrupted-stream", "application/pdf")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid or corrupted PDF file", response.json()["detail"])

    def test_upload_rejects_blank_pdf_without_text(self):
        blank_pdf = _make_pdf_bytes(text=None)
        response = self.client.post(
            "/upload",
            files={"file": ("blank.pdf", blank_pdf, "application/pdf")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("No readable text found", response.json()["detail"])

    @patch.object(api, "MAX_UPLOAD_BYTES", 10)
    def test_upload_rejects_oversized_file(self):
        response = self.client.post(
            "/upload",
            files={"file": ("big.pdf", b"%PDF-1.4\n" + b"0" * 50, "application/pdf")},
        )
        self.assertEqual(response.status_code, 413)

    @patch("api.build_index")
    @patch("api.get_all_chunks", return_value=[{"document": "valid.pdf", "page": 1, "chunk_id": 1, "text": "Solar test content."}])
    @patch("api.replace_document")
    @patch("api.generate_embeddings", return_value=[[0.1, 0.2, 0.3]])
    def test_upload_valid_pdf_processes_and_saves(
        self,
        _mock_embed,
        mock_replace,
        _mock_all_chunks,
        mock_build_index,
    ):
        valid_pdf = _make_pdf_bytes("AskMyDocs integration test paragraph for PDF indexing.")
        with tempfile.TemporaryDirectory() as tmp_dir:
            with patch.object(api, "UPLOAD_DIR", Path(tmp_dir)):
                response = self.client.post(
                    "/upload",
                    files={"file": ("valid.pdf", valid_pdf, "application/pdf")},
                )
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertEqual(data["status"], "success")
                self.assertEqual(data["filename"], "valid.pdf")
                self.assertGreaterEqual(data["total_chunks"], 1)
                self.assertTrue((Path(tmp_dir) / "valid.pdf").exists())
                mock_replace.assert_called_once()
                mock_build_index.assert_called_once()

    def test_ask_rejects_empty_and_punctuation_questions(self):
        empty_res = self.client.post("/ask", json={"question": "   "})
        self.assertEqual(empty_res.status_code, 400)

        punct_res = self.client.post("/ask", json={"question": "???"})
        self.assertEqual(punct_res.status_code, 400)

    @patch("api.get_documents_summary", return_value=[])
    def test_ask_requires_uploaded_document(self, _mock_summary):
        response = self.client.post("/ask", json={"question": "What is HSSP?"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("upload a PDF document", response.json()["detail"])

    @patch("api.get_documents_summary", return_value=[{"filename": "doc.pdf", "chunk_count": 2}])
    @patch(
        "api.ask_question",
        return_value={
            "answer": "HSSP is administered by NREO.",
            "chunks": [{"document": "doc.pdf", "page": 1, "text": "NREO administers HSSP."}],
        },
    )
    def test_ask_returns_answer_and_sources_for_valid_question(self, _mock_ask, _mock_summary):
        response = self.client.post("/ask", json={"question": "Who administers HSSP?"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["answer"], "HSSP is administered by NREO.")
        self.assertEqual(len(payload["sources"]), 1)
        self.assertEqual(payload["sources"][0]["document"], "doc.pdf")

    @patch("api.get_documents_summary", return_value=[{"filename": "doc.pdf", "chunk_count": 2}])
    @patch(
        "api.ask_question",
        return_value={
            "answer": NOT_FOUND_ANSWER,
            "chunks": [{"document": "doc.pdf", "page": 1, "text": "Irrelevant."}],
        },
    )
    def test_ask_suppresses_sources_when_not_found(self, _mock_ask, _mock_summary):
        response = self.client.post("/ask", json={"question": "What is the deadline?"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["answer"], NOT_FOUND_ANSWER)
        self.assertEqual(payload["sources"], [])


if __name__ == "__main__":
    unittest.main()
