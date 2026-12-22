"""Split page text into overlapping chunks that never cross a page boundary."""

CHUNK_SIZE = 2000
OVERLAP = 200


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> list[str]:
    if not 0 <= overlap < size // 2:
        raise ValueError(f"overlap must be between 0 and size // 2 (got {overlap=}, {size=})")
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            # break at the last space in the second half of the window, not mid-word
            cut = text.rfind(" ", start + size // 2, end)
            if cut != -1:
                end = cut
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = end - overlap  # overlap keeps context that straddles a cut
    return chunks
