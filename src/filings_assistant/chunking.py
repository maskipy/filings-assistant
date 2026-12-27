"""Split page text into overlapping chunks that never cross a page boundary."""

import re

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


def compact_tables(text: str) -> str:
    """Strip the padding Docling adds inside Markdown table rows; other lines are unchanged."""
    out = []
    for line in text.split("\n"):
        if not line.lstrip().startswith("|"):
            out.append(line)
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # a separator row has only -/: in every cell; an empty cell is not a separator
        if all(c and set(c) <= {"-", ":"} for c in cells):
            cells = ["---"] * len(cells)
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


HEADING = re.compile(r"^#{1,6}\s+")
Block = tuple[str, str]  # (kind, text) with kind in "heading" | "table" | "text"


def split_blocks(text: str) -> list[Block]:
    """Split Markdown into headings, tables (consecutive | lines) and paragraphs."""
    blocks: list[Block] = []
    kind, lines = None, []

    def flush() -> None:
        if lines:
            blocks.append((kind, "\n".join(lines).strip()))
            lines.clear()

    for line in text.split("\n"):
        if line.lstrip().startswith("|"):
            new = "table"
        elif HEADING.match(line):
            new = "heading"
        elif line.strip():
            new = "text"
        else:  # a blank line ends a paragraph or a table
            flush()
            kind = None
            continue
        if new != kind or new == "heading":
            flush()
            kind = new
        lines.append(line)
    flush()
    return blocks


def split_table(table: str, size: int) -> list[str]:
    """Split a table that is longer than size into pieces, repeating its header in each."""
    rows = table.split("\n")
    has_sep = len(rows) > 1 and set(rows[1].replace("|", "").replace(" ", "")) <= {"-", ":"}
    header = rows[:2] if has_sep else rows[:1]
    pieces, current = [], list(header)
    for row in rows[len(header) :]:
        if len(current) > len(header) and len("\n".join([*current, row])) > size:
            pieces.append("\n".join(current))
            current = list(header)
        current.append(row)
    pieces.append("\n".join(current))
    return pieces


def structure_chunks(
    text: str, size: int = CHUNK_SIZE, heading: str = ""
) -> tuple[list[tuple[str, str]], str]:
    """Pack whole blocks into chunks of about size characters.

    A heading starts a new chunk, but a heading is never left alone: consecutive headings stay
    together, a heading stays with the block that follows it (the chunk may then exceed size by
    the heading's length), and headings at the end of a page are dropped (they are still carried
    to the next page). A table is never cut mid-row (a long table is split with its header
    repeated); a long paragraph falls back to chunk_text. Returns (heading, chunk) pairs and the
    last heading, so the caller can carry it to the next page of the same filing.
    """
    chunks: list[tuple[str, str]] = []
    current: list[str] = []
    only_headings = False  # True while current holds nothing but headings
    current_heading = heading

    def flush() -> None:
        if current:
            chunks.append((current_heading, "\n\n".join(current)))
            current.clear()

    for kind, block in split_blocks(text):
        if kind == "heading":
            if not only_headings:
                flush()
                current_heading = HEADING.sub("", block).strip()
            heading = HEADING.sub("", block).strip()
            current.append(block)
            only_headings = True
            continue
        pieces = [block]
        if len(block) > size:
            pieces = split_table(block, size) if kind == "table" else chunk_text(block, size)
        for piece in pieces:
            if current and not only_headings and len("\n\n".join([*current, piece])) > size:
                flush()
            current.append(piece)
            only_headings = False
    if only_headings:
        current.clear()  # headings at the end of the page: carried to the next page instead
    flush()
    return chunks, heading
