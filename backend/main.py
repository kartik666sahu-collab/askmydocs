from backend.embeddings import generate_embeddings
from backend.vector_store import search_documents, get_chunks_by_ids
from backend.keyword_search import keyword_search
from backend.reranker import rerank_chunks
from backend.llm import NOT_FOUND_ANSWER, generate_answer


def _starts_mid_sentence(text):
    stripped = text.lstrip()
    if not stripped:
        return False
    if stripped.lower().startswith("etc."):
        return False
    return stripped[0].islower() or stripped[0] in ",;)]-"


def _ends_mid_sentence(text):
    stripped = text.rstrip()
    if not stripped:
        return False
    if stripped[-1] in ".?!:\"')]":
        return False
    # Ignore trailing section numbers or short title-cased headings at chunk end.
    last_line = stripped.splitlines()[-1].strip()
    if last_line and all(part.replace(".", "").isdigit() for part in last_line.split()):
        return False
    return True


def _expand_split_boundaries(
    selected_chunks,
    question="",
    fetch_fn=get_chunks_by_ids,
    rerank_fn=rerank_chunks,
    min_score=0.7,
    min_neighbor_score=0.85,
    max_anchors=2,
):
    """Fetch and verify adjacent sibling chunks when top selected chunks split mid-sentence."""
    if not selected_chunks:
        return []

    existing_keys = {
        (c["document"], c["page"], c["chunk_id"]) for c in selected_chunks
    }
    requests_by_anchor = []
    needed_ids = []

    for chunk in selected_chunks[:max_anchors]:
        if chunk.get("rerank_score", 0.0) < min_score:
            continue
        doc = chunk["document"]
        page = chunk["page"]
        cid = chunk["chunk_id"]
        prev_id = None
        next_id = None

        if _starts_mid_sentence(chunk["text"]) and cid > 1:
            prev_key = (doc, page, cid - 1)
            if prev_key not in existing_keys:
                prev_id = f"{doc}_page{page}_chunk{cid - 1}"
                needed_ids.append(prev_id)
                existing_keys.add(prev_key)

        if _ends_mid_sentence(chunk["text"]):
            next_key = (doc, page, cid + 1)
            if next_key not in existing_keys:
                next_id = f"{doc}_page{page}_chunk{cid + 1}"
                needed_ids.append(next_id)
                existing_keys.add(next_key)

        if prev_id or next_id:
            requests_by_anchor.append(((doc, page, cid), prev_id, next_id))

    if not needed_ids:
        return selected_chunks

    fetched = fetch_fn(needed_ids)
    if not fetched:
        return selected_chunks

    scored_neighbors = rerank_fn(question, fetched) if question else fetched
    fetched_by_id = {
        f"{c['document']}_page{c['page']}_chunk{c['chunk_id']}": c
        for c in scored_neighbors
        if c.get("rerank_score", 1.0) >= min_neighbor_score
    }
    if not fetched_by_id:
        return selected_chunks

    anchor_map = {
        anchor_key: (prev_id, next_id)
        for anchor_key, prev_id, next_id in requests_by_anchor
    }

    expanded = []
    for chunk in selected_chunks:
        key = (chunk["document"], chunk["page"], chunk["chunk_id"])
        prev_id, next_id = anchor_map.get(key, (None, None))
        if prev_id and prev_id in fetched_by_id:
            expanded.append(fetched_by_id[prev_id])
        expanded.append(chunk)
        if next_id and next_id in fetched_by_id:
            expanded.append(fetched_by_id[next_id])

    return expanded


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


def _is_valid_question(question):
    """Return True if the question contains at least one alphanumeric character."""
    return bool(question and any(ch.isalnum() for ch in question))


def ask_question(question, top_k=5, candidate_pool=30):
    print(f"\nQuestion: {question}")

    if not _is_valid_question(question):
        return {
            "question": question,
            "answer": "Please enter a valid question.",
            "sources": [],
            "chunks": [],
        }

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
            if chunk["rerank_score"] >= best_score - 0.02
        ][:top_k]
        selected_chunks = _expand_split_boundaries(selected_chunks, question=question)
        for chunk in selected_chunks:
            print(
                f"Selected page={chunk['page']}, "
                f"chunk={chunk['chunk_id']}, "
                f"score={chunk.get('rerank_score')}, "
                f"text={chunk['text'][:150]}"
            )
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

    if answer.strip().lower() == NOT_FOUND_ANSWER.lower():
        selected_chunks = []
        sources = []
    else:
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
