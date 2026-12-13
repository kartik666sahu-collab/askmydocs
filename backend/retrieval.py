
from backend.embeddings import generate_embeddings
from backend.vector_store import search_documents


def retrieve_documents(question, n_results=5):
    # 1. Generate an expanded search query
    search_query = question

    print("\nExpanded Search Query:")
    print(search_query)

    # 2. Convert expanded query into an embedding
    query_embedding = generate_embeddings([search_query])[0]

    # 3. Search the vector database
    results = search_documents(
        query_embedding,
        n_results=n_results
    )

    # 4. Prepare retrieved chunks
    retrieved_chunks = []

    for i in range(len(results["documents"][0])):
        distance = results["distances"][0][i]

        if distance <= 0.5:
            retrieved_chunks.append({
                "text": results["documents"][0][i],
                "document": results["metadatas"][0][i]["document"],
                "page": results["metadatas"][0][i]["page"],
                "distance": distance
            })

    return retrieved_chunks
