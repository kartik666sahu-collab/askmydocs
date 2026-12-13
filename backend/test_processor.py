from backend.document_processor import process_document

pdf_path = "data/uploads/PMJVK_Guidelines.pdf"

chunks = process_document(pdf_path)

print("Total chunks:", len(chunks))

for item in chunks[:3]:
    print("\n", item)

from collections import Counter

page_counts = Counter(
    item["page"] for item in chunks
)

print("\nChunks per page:")

for page, count in page_counts.items():
    print(f"Page {page}: {count} chunks")

for chunk in chunks:
    if chunk["page"] == 6:
        print(f"\nChunk ID: {chunk['chunk_id']}")
        print(chunk["text"])
        print("-" * 50)