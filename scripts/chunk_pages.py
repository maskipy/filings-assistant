"""Split every page into chunks and store them (embeddings come later)."""

import psycopg

from filings_assistant.chunking import chunk_text
from filings_assistant.config import settings

UPSERT = """
INSERT INTO chunks (doc_name, page_num, chunk_idx, text)
VALUES (%s, %s, %s, %s)
ON CONFLICT (doc_name, page_num, chunk_idx) DO UPDATE
SET text = EXCLUDED.text,
    embedding = CASE WHEN chunks.text = EXCLUDED.text THEN chunks.embedding END
"""

with psycopg.connect(settings.database_url) as conn:
    pages = conn.execute("SELECT doc_name, page_num, text FROM pages ORDER BY 1, 2").fetchall()
    rows = [
        (doc, page, i, chunk)
        for doc, page, text in pages
        for i, chunk in enumerate(chunk_text(text))
    ]
    with conn.cursor() as cur:
        cur.executemany(UPSERT, rows)
    print(f"{len(pages)} pages -> {len(rows)} chunks")
