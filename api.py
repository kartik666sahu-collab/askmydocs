import os
import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.document_processor import process_document
from backend.embeddings import generate_embeddings
from backend.keyword_search import build_index
from backend.llm import NOT_FOUND_ANSWER
from backend.main import ask_question
from backend.vector_store import (
    delete_document,
    get_all_chunks,
    get_documents_summary,
    replace_document,
)


DEFAULT_CORS_ORIGINS = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:4173",
    "http://localhost:4173",
]


def _get_cors_origins():
    raw = os.getenv("CORS_ORIGINS", "").strip()
    if not raw:
        return DEFAULT_CORS_ORIGINS
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "data/uploads"))


app = FastAPI(
    title="AskMyDocs API",
    description="API for the AskMyDocs document assistant",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to AskMyDocs API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/documents")
def list_documents():
    documents = get_documents_summary()
    return {
        "documents": documents,
        "total_documents": len(documents),
        "total_chunks": sum(doc["chunk_count"] for doc in documents),
    }


@app.delete("/documents/{filename}")
def remove_document(filename: str):
    safe_filename = Path(filename).name
    if (
        not safe_filename
        or safe_filename != filename
        or safe_filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename."
        )

    try:
        deleted_chunks = delete_document(safe_filename)
        if deleted_chunks == 0:
            raise HTTPException(
                status_code=404,
                detail=f"Document '{safe_filename}' was not found."
            )

        build_index(get_all_chunks())

        upload_root = UPLOAD_DIR.resolve()
        file_path = (UPLOAD_DIR / safe_filename).resolve()
        if file_path.is_file() and upload_root in file_path.parents:
            file_path.unlink()

        return {
            "status": "success",
            "filename": safe_filename,
            "deleted_chunks": deleted_chunks,
            "message": f"Successfully deleted {safe_filename}",
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document deletion failed: {str(error)}"
        )


@app.post("/upload")
def upload_pdf(file: UploadFile = File(...)):
    # Validate filename and extension
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename provided."
        )

    filename = Path(file.filename).name

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    temp_dir = None
    try:
        raw_bytes = file.file.read()

        if not raw_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        if len(raw_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"PDF exceeds maximum allowed size of {MAX_UPLOAD_MB} MB."
            )

        if not raw_bytes.lstrip().startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file. Please upload a valid PDF document."
            )

        # Process in a temporary directory first so invalid PDFs never pollute data/uploads
        temp_dir = tempfile.mkdtemp(prefix="askmydocs_upload_")
        temp_pdf_path = Path(temp_dir) / filename
        temp_pdf_path.write_bytes(raw_bytes)

        try:
            chunks = process_document(str(temp_pdf_path))
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            ) from error

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No readable text chunks could be extracted from this PDF."
            )

        embeddings = generate_embeddings(
            [chunk["text"] for chunk in chunks]
        )

        replace_document(
            filename,
            chunks,
            embeddings
        )
        build_index(get_all_chunks())

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        shutil.move(str(temp_pdf_path), str(UPLOAD_DIR / filename))

        return {
            "status": "success",
            "filename": filename,
            "total_chunks": len(chunks),
            "message": f"Successfully processed {filename}"
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"PDF processing failed: {str(error)}"
        )

    finally:
        file.file.close()
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)


class QuestionRequest(BaseModel):
    question: str


@app.post("/ask")
def ask(request: QuestionRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please enter a question."
        )

    if not any(ch.isalnum() for ch in question):
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid question."
        )

    if not get_documents_summary():
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF document before asking a question."
        )

    try:
        result = ask_question(question)
        answer = result["answer"]
        is_not_found = answer.strip().lower() == NOT_FOUND_ANSWER.lower()

        return {
            "answer": answer,
            "sources": [] if is_not_found else [
                {
                    "document": chunk["document"],
                    "page": chunk["page"],
                    "text": chunk["text"]
                }
                for chunk in result["chunks"]
            ]
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Question answering failed: {str(error)}"
        )
