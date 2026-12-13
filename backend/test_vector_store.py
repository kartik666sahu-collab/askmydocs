
from backend.document_processor import process_document
from backend.embeddings import generate_embeddings
from backend.vector_store import add_documents

# 1. Process the PDF into chunks
pdf_path = "data/uploads/PMJVK_Guidelines.pdf"
chunks = process_document(pdf_path)

print("Total chunks:", len(chunks))

# 2. Generate embeddings for all chunks
print("First chunk:", chunks[0])
print("Available keys:", chunks[0].keys())
texts = [chunk["text"] for chunk in chunks]
embeddings = generate_embeddings(texts)

print("Total embeddings:", len(embeddings))

# 3. Store chunks and embeddings in ChromaDB
add_documents(chunks, embeddings)
