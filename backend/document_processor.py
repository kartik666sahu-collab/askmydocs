from backend.pdf_processor import extract_pdf
from backend.chunker import chunk_text

def process_document(pdf_path):
    extracted_pages = extract_pdf(pdf_path)
    all_chunks = []
    for page in extracted_pages:
        text = page["text"]
        chunks = chunk_text(text)
        for chunk_id, chunk in enumerate(chunks):
            chunk_data = {
                "document": page["document"],
                "page": page["page"],
                "chunk_id": chunk_id + 1,
                "text": chunk
            }
            all_chunks.append(chunk_data)
    return all_chunks