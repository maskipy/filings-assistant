"""Vector search over chunks, returned as ranked pages."""

import numpy as np
import psycopg

from filings_assistant.embed import embed_query
from filings_assistant.metrics import Page

SEARCH = """
SELECT doc_name, page_num, 1 - (embedding <=> %(q)s) AS similarity, text
FROM chunks
WHERE embedding IS NOT NULL AND (%(doc)s::text IS NULL OR doc_name = %(doc)s)
ORDER BY embedding <=> %(q)s
LIMIT %(n)s
"""

Hit = tuple[str, int, float, str]  # (doc_name, page_num, similarity, text)


def search_chunks(
    conn: psycopg.Connection, question: str, n: int = 20, doc_name: str | None = None
) -> list[Hit]:
    q = np.array(embed_query(question), dtype=np.float32)
    return conn.execute(SEARCH, {"q": q, "doc": doc_name, "n": n}).fetchall()


def top_pages(hits: list[Hit], k: int = 5) -> list[Page]:
    """Unique pages in order of their best chunk, so several chunks of one page count once."""
    pages: list[Page] = []
    for doc, page, *_ in hits:
        if (doc, page) not in pages:
            pages.append((doc, page))
        if len(pages) == k:
            break
    return pages
