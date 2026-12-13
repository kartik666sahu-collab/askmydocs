import pymupdf
from pathlib import Path

def extract_pdf(pdf_path):
    extracted_pages = []
    with pymupdf.open(pdf_path) as document:
    
        for page_num, page in enumerate(document, start=1):
            text = page.get_text().strip()
        
            if text:
                page_data = {
                    "document": Path(pdf_path).name,
                    "page": page_num,
                    "text": text
                }
                extracted_pages.append(page_data)

    return extracted_pages

if __name__ == "__main__":

    pdf_path = "data/uploads/PMJVK_Guidelines.pdf"

    pages = extract_pdf(pdf_path)

    print(f"Total pages extracted: {len(pages)}")

    for page in pages:  # Print the first 2 pages for demonstration
        preview = " ".join(page["text"].split())[:200]

        print("\n" + "-" * 60)
        print(f"Filename    : {page['document']}")
        print(f"Page number : {page['page']}")
        print(f"Text preview: {preview}")
