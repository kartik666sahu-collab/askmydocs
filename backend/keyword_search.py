import re
from rank_bm25 import BM25Okapi

from backend.document_processor import process_document

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*%?")

chunks = []
bm25 = None


def tokenize(text):
    """Tokenize text while preserving numbers, percentages, and section numbers."""
    return _TOKEN_PATTERN.findall(text.lower())


def build_index(doc_chunks):
    """Build or rebuild the in-memory BM25 index from document chunks."""
    global chunks, bm25
    chunks = list(doc_chunks)
    tokenized_chunks = [tokenize(chunk["text"]) for chunk in chunks]
    bm25 = BM25Okapi(tokenized_chunks)


def _ensure_index():
    if bm25 is None:
        build_index(process_document("data/uploads/PMJVK_Guidelines.pdf"))


def keyword_search(query, n_results=5):
    _ensure_index()
    tokenized_query = tokenize(query)
    if not tokenized_query or not chunks:
        return []

    scores = bm25.get_scores(tokenized_query)

    ranked_indices = sorted(
        range(len(scores)),
        key=lambda i: scores[i],
        reverse=True,
    )[:n_results]

    return [
        {
            **chunks[index],
            "bm25_score": float(scores[index]),
        }
        for index in ranked_indices
    ]
