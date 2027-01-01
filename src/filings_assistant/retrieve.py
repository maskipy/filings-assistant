"""Vector search over chunks, returned as ranked pages."""

import numpy as np
import psycopg
from psycopg import sql

from filings_assistant.embed import embed_query, rerank_order
from filings_assistant.metrics import Page

SEARCH = sql.SQL("""
SELECT doc_name, page_num, 1 - (embedding <=> %(q)s) AS similarity, text
FROM {table}
WHERE embedding IS NOT NULL
  AND (%(doc)s::text IS NULL OR doc_name = %(doc)s)
  AND (%(docs)s::text[] IS NULL OR doc_name = ANY(%(docs)s))
ORDER BY embedding <=> %(q)s
LIMIT %(n)s
""")

Hit = tuple[str, int, float, str]  # (doc_name, page_num, similarity, text)


def search_chunks(
    conn: psycopg.Connection,
    question: str,
    n: int = 20,
    doc_name: str | None = None,
    table: str = "chunks",
    docs: list[str] | None = None,
) -> list[Hit]:
    """Nearest chunks to the question; doc_name limits to one filing, docs to a list of them."""
    q = np.array(embed_query(question), dtype=np.float32)
    query = SEARCH.format(table=sql.Identifier(table))  # a table name can't be a %s parameter
    return conn.execute(query, {"q": q, "doc": doc_name, "docs": docs, "n": n}).fetchall()


def top_pages(hits: list[Hit], k: int = 5) -> list[Page]:
    """Unique pages in order of their best chunk, so several chunks of one page count once."""
    pages: list[Page] = []
    for doc, page, *_ in hits:
        if (doc, page) not in pages:
            pages.append((doc, page))
        if len(pages) == k:
            break
    return pages


def rerank(question: str, hits: list[Hit]) -> list[Hit]:
    """Same hits, reordered by the reranker."""
    order = rerank_order(question, [text for *_, text in hits])
    return [hits[i] for i in order]
