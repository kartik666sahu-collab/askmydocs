
from backend.embeddings import generate_embeddings
from backend.vector_store import search_documents
from backend.keyword_search import keyword_search
from backend.llm import generate_answer


# Two search queries
original_query = "What was the PMJVK budget for the financial year 2026-27?"

expanded_query = (
    "PMJVK objective purpose aims, "
    "infrastructure development, community assets, "
    "identified areas, development deficits, "
    "socio-economic development"
)

# Store results from dense searches
all_results = []

# Run BM25 keyword search
bm25_results = keyword_search(
    "objectives of the scheme improve socio-economic condition basic amenities quality of life reducing imbalances",
    n_results=20
)

for query in [original_query, expanded_query]:

    # Generate embedding
    query_embedding = generate_embeddings([query])[0]

    # Search vector database
    results = search_documents(query_embedding, n_results=10)

    all_results.append(results)

# Combine results and remove duplicate chunks
# Add BM25 results to the search lists
all_results.append({
    "documents": [[chunk["text"] for chunk in bm25_results]],
    "metadatas": [[
        {
            "document": chunk["document"],
            "page": chunk["page"],
            "chunk_id": chunk["chunk_id"]
        }
        for chunk in bm25_results
    ]]
})


# Combine results using Reciprocal Rank Fusion (RRF)
combined_results = {}
k = 60

print("\nTotal search result lists:", len(all_results))

for results in all_results:
    for i in range(len(results["documents"][0])):

        metadata = results["metadatas"][0][i]

        chunk_id = (
            metadata["document"],
            metadata["page"],
            metadata["chunk_id"]
        )

        rank = i + 1
        score = 1 / (k + rank)

        if chunk_id not in combined_results:
            combined_results[chunk_id] = {
                "text": results["documents"][0][i],
                "metadata": metadata,
                "rrf_score": 0
            }

        combined_results[chunk_id]["rrf_score"] += score


print("\nBM25 results:")
for rank, chunk in enumerate(bm25_results, start=1):
    print(
        f"Rank: {rank} | "
        f"Page: {chunk['page']} | "
        f"Chunk: {chunk['chunk_id']}"
    )


# Sort chunks by RRF score (highest first)
ranked_chunks = sorted(
    combined_results.values(),
    key=lambda chunk: chunk["rrf_score"],
    reverse=True
)

print("\nTop 5 relevant candidates:")

for chunk in ranked_chunks[:5]:
    print(
        chunk["metadata"]["document"],
        "| Page:", chunk["metadata"]["page"],
        "| Score:", chunk["rrf_score"]
    )

# Display ranked results
for i, chunk in enumerate(ranked_chunks, start=1):
    print(f"\nRank: {i}")
    print("RRF Score:", chunk["rrf_score"])
    print("Metadata:", chunk["metadata"])
    print("Text:", chunk["text"])
    print("-" * 60)

print("\nTotal unique chunks:", len(ranked_chunks))


# Take the top 5 RRF-ranked chunks
candidate_chunks = []

for item in ranked_chunks[:5]:
    candidate_chunks.append({
        "text": item["text"],
        "document": item["metadata"]["document"],
        "page": item["metadata"]["page"],
        "chunk_id": item["metadata"]["chunk_id"]
    })

print("\nFinal retrieved chunks:")

for rank, chunk in enumerate(candidate_chunks, start=1):
    print(f"\nRank: {rank}")
    print(f"Page: {chunk['page']}")
    print(f"Chunk: {chunk['chunk_id']}")
    print(f"Text: {chunk['text'][:300]}")

# Generate answer using retrieved chunks
answer = generate_answer(
    original_query,
    candidate_chunks
)

print("\nAskMyDocs Answer:")
print(answer)
print("\nTargeted BM25 test:")

results = keyword_search(
    "Central Government Organisations 100% share Centre funding",
    n_results=10
)

for rank, chunk in enumerate(results, start=1):
    print(
        f"Rank: {rank} | "
        f"Page: {chunk['page']} | "
        f"Chunk: {chunk['chunk_id']}"
    )
    print(chunk["text"][:300])
    print("-" * 50)