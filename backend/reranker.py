
from sentence_transformers import CrossEncoder

# Load the cross-encoder model (prefer local cache to avoid network delays when offline)
MODEL_NAME = "BAAI/bge-reranker-v2-m3"
try:
    reranker_model = CrossEncoder(MODEL_NAME, local_files_only=True)
except OSError:
    reranker_model = CrossEncoder(MODEL_NAME)


def rerank_chunks(question, chunks):
    if not chunks:
        return []

    pairs = []
    for chunk in chunks:
        doc_name = chunk.get("document")
        passage = f"Document: {doc_name}\n{chunk['text']}" if doc_name else chunk["text"]
        pairs.append((question, passage))

    scores = reranker_model.predict(pairs)

    ranked_chunks = []

    for chunk, score in zip(chunks, scores):
        ranked_chunks.append({
            **chunk,
            "rerank_score": float(score)
        })

    ranked_chunks.sort(
        key=lambda chunk: chunk["rerank_score"],
        reverse=True
    )

    return ranked_chunks
