import re


def _find_split_point(text, start, target_end):
    """Find a clean boundary before target_end so words and clauses stay intact."""
    if target_end >= len(text):
        return len(text)

    min_split = start + (target_end - start) // 2
    for sep in ("\n\n", "\n", ". ", " "):
        idx = text.rfind(sep, min_split, target_end)
        if idx != -1:
            return idx + len(sep)

    return target_end


def chunk_text(text, chunk_size=500, overlap=100):
    """Split text into overlapping chunks aligned to natural boundaries."""
    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be non-negative and smaller than chunk size")

    text = text.strip()
    if not text:
        return []

    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        target_end = min(start + chunk_size, text_len)
        end = _find_split_point(text, start, target_end)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break

        next_start = max(start + 1, end - overlap)
        # Advance to the start of the next word if next_start lands mid-word.
        if next_start > 0 and not text[next_start - 1].isspace():
            match = re.search(r"\s+", text[next_start:end])
            if match:
                next_start += match.end()
        start = next_start

    return chunks