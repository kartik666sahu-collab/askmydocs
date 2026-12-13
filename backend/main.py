from backend.embeddings import generate_embeddings
from backend.vector_store import search_documents
from backend.keyword_search import keyword_search
from backend.reranker import rerank_chunks
from backend.llm import generate_answer


def _rrf_fuse(dense_results, bm25_results, k=60):
    """Combine dense vector results and BM25 results using Reciprocal Rank Fusion."""
    result_lists = [
        dense_results,
        {
            "documents": [[chunk["text"] for chunk in bm25_results]],
            "metadatas": [[
                {
                    "document": chunk["document"],
                    "page": chunk["page"],
                    "chunk_id": chunk["chunk_id"],
                }
                for chunk in bm25_results
            ]],
        },
    ]

    combined = {}
    for results in result_lists:
        docs = results["documents"][0]
        metas = results["metadatas"][0]
        for rank, (text, metadata) in enumerate(zip(docs, metas), start=1):
            key = (metadata["document"], metadata["page"], metadata["chunk_id"])
            if key not in combined:
                combined[key] = {
                    "text": text,
                    "document": metadata["document"],
                    "page": metadata["page"],
                    "chunk_id": metadata["chunk_id"],
                    "rrf_score": 0.0,
                }
            combined[key]["rrf_score"] += 1.0 / (k + rank)

    return sorted(combined.values(), key=lambda c: c["rrf_score"], reverse=True)


def ask_question(question, top_k=5, candidate_pool=30):
    print(f"\nQuestion: {question}")

    # 1. Hybrid retrieval: dense vector search + BM25 keyword search
    query_embedding = generate_embeddings([question])[0]
    dense_results = search_documents(query_embedding, n_results=candidate_pool)
    bm25_results = keyword_search(question, n_results=candidate_pool)

    # 2. Reciprocal Rank Fusion
    rrf_candidates = _rrf_fuse(dense_results, bm25_results)[:candidate_pool]

    # 3. Cross-encoder reranking
    reranked = rerank_chunks(question, rrf_candidates)

    if reranked:
        best_score = reranked[0]["rerank_score"]

        selected_chunks = [
            chunk for chunk in reranked
            if chunk["rerank_score"] >= best_score - 0.05
        ][:top_k]
    else:
        selected_chunks = []

    print("\nSelected chunks:")
    for chunk in selected_chunks:
        print(
            f"\nPage: {chunk['page']} | Chunk: {chunk['chunk_id']} "
            f"| Rerank: {chunk['rerank_score']:.4f}"
        )
        print(chunk["text"])

    # 4. Generate the answer
    answer = generate_answer(question, selected_chunks)
    print("\nFINAL GENERATED ANSWER:\n", answer)

    # 5. Deduplicate sources in ranked order
    sources = []
    for chunk in selected_chunks:
        source = {"document": chunk["document"], "page": chunk["page"]}
        if source not in sources:
            sources.append(source)

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "chunks": selected_chunks,
    }


if __name__ == "__main__":
    result = ask_question(
        "What percentage of PMJVK resources is earmarked for women/girl-centric projects?"
    )

    print("\nAnswer:")
    print(result["answer"])

    print("\nSources:")
    for source in result["sources"]:
        print(f"- {source['document']} | Page {source['page']}")
