import re
from pathlib import Path
import pymupdf


def _fix_zapf_rupee_symbol(page, text):
    """Replace 'I' extracted from ZapfDingbats before numeric amounts with '₹'."""
    if not any("ZapfDingbats" in font[3] for font in page.get_fonts()):
        return text

    numeric_suffixes = set()
    for block in page.get_text("dict").get("blocks", []):
        for line in block.get("lines", []):
            spans = line.get("spans", [])
            for idx, span in enumerate(spans[:-1]):
                if (
                    "ZapfDingbats" in span.get("font", "")
                    and span.get("text", "").strip() == "I"
                ):
                    next_text = spans[idx + 1].get("text", "").lstrip()
                    match = re.match(r"(\d[\d,]*(?:\.\d+)?)", next_text)
                    if match:
                        numeric_suffixes.add(match.group(1))

    for num in numeric_suffixes:
        text = re.sub(rf"\bI(?={re.escape(num)})", "₹", text)

    return text


def extract_pdf(pdf_path):
    """Extract readable text from each page of a PDF, raising ValueError on invalid files."""
    extracted_pages = []
    try:
        with pymupdf.open(pdf_path) as document:
            if document.needs_pass:
                raise ValueError("Password-protected PDFs are not supported.")

            for page_num, page in enumerate(document, start=1):
                text = page.get_text().strip()

                if text:
                    text = _fix_zapf_rupee_symbol(page, text)
                    page_data = {
                        "document": Path(pdf_path).name,
                        "page": page_num,
                        "text": text
                    }
                    extracted_pages.append(page_data)
    except ValueError:
        raise
    except Exception as error:
        raise ValueError(f"Invalid or corrupted PDF file: {error}") from error

    if not extracted_pages:
        raise ValueError(
            "No readable text found in this PDF. Scanned image-only or blank PDFs are not supported."
        )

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
