import chromadb

# Create a persistent database
client = chromadb.PersistentClient(
    path="data/chroma_db"
)

# Create or connect to a collection
collection = client.get_or_create_collection(
    name="government_documents_cosine",
    metadata={"hnsw:space": "cosine"}
)

def replace_document(document_name, chunks, embeddings):
    """Replace all stored chunks for a document so re-indexing leaves no stale IDs."""
    collection.delete(where={"document": document_name})
    add_documents(chunks, embeddings)


def delete_document(document_name):
    """Delete all stored chunks for a document and return the count removed."""
    existing = collection.get(where={"document": document_name}, include=[])
    ids = existing.get("ids", [])
    if not ids:
        return 0
    collection.delete(ids=ids)
    return len(ids)


def add_documents(chunks, embeddings):
    ids = []
    documents = []
    metadatas = []

    for chunk in chunks:
        ids.append(
            f"{chunk['document']}_page{chunk['page']}_chunk{chunk['chunk_id']}"
        )

        documents.append(chunk["text"])

        metadatas.append({
            "document": chunk["document"],
            "page": chunk["page"],
            "chunk_id": chunk["chunk_id"]
        })

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print(f"Successfully stored {len(ids)} chunks.")


def search_documents(query_embedding, n_results=5):
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=["documents", "metadatas", "distances"]
    )

    return results


def get_all_chunks():
    """Return all chunks currently stored in ChromaDB."""
    results = collection.get(include=["documents", "metadatas"])
    all_chunks = []
    for text, metadata in zip(results.get("documents", []), results.get("metadatas", [])):
        if metadata is None:
            continue
        all_chunks.append({
            "text": text,
            "document": metadata["document"],
            "page": metadata["page"],
            "chunk_id": metadata["chunk_id"],
        })
    return all_chunks


def get_documents_summary():
    """Return sorted document metadata summaries with chunk counts."""
    results = collection.get(include=["metadatas"])
    counts = {}
    for metadata in results.get("metadatas", []):
        if metadata is None:
            continue
        doc_name = metadata.get("document")
        if doc_name:
            counts[doc_name] = counts.get(doc_name, 0) + 1

    return [
        {"filename": name, "chunk_count": counts[name]}
        for name in sorted(counts)
    ]


def get_chunks_by_ids(ids):
    """Fetch specific chunks by their deterministic IDs."""
    if not ids:
        return []

    results = collection.get(
        ids=ids,
        include=["documents", "metadatas"]
    )

    fetched = []
    for text, metadata in zip(results.get("documents", []), results.get("metadatas", [])):
        if metadata is None:
            continue
        fetched.append({
            "text": text,
            "document": metadata["document"],
            "page": metadata["page"],
            "chunk_id": metadata["chunk_id"],
        })

    return fetched
