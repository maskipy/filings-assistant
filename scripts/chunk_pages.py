"""Split every page into chunks and store them (embeddings come later).

M1: pages -> chunks (defaults).
M2: --source pages_v2 --target chunks_v2 --compact-tables --structure and --prefix.
"""

import argparse

from psycopg import sql

from filings_assistant.chunking import chunk_text, compact_tables, structure_chunks
from filings_assistant.db import connect

parser = argparse.ArgumentParser()
parser.add_argument("--source", default="pages", help="table to read pages from")
parser.add_argument("--target", default="chunks", help="table to write chunks to")
parser.add_argument("--compact-tables", action="store_true", help="strip Markdown table padding")
parser.add_argument(
    "--structure", action="store_true", help="chunk by headings, paragraphs and tables"
)
parser.add_argument("--prefix", action="store_true", help="start each chunk with filing + heading")
args = parser.parse_args()

UPSERT = sql.SQL("""
INSERT INTO {target} (doc_name, page_num, chunk_idx, text)
VALUES (%s, %s, %s, %s)
ON CONFLICT (doc_name, page_num, chunk_idx) DO UPDATE
SET text = EXCLUDED.text,
    embedding = CASE WHEN {target}.text = EXCLUDED.text THEN {target}.embedding END
""").format(target=sql.Identifier(args.target))
PAGES = sql.SQL("SELECT doc_name, page_num, text FROM {source} ORDER BY 1, 2").format(
    source=sql.Identifier(args.source)
)

with connect() as conn:
    pages = conn.execute(PAGES).fetchall()
    rows = []
    previous_doc, heading = None, ""
    for doc, page, text in pages:  # ordered by filing, then page
        if doc != previous_doc:
            previous_doc, heading = doc, ""  # headings are carried across pages of one filing
        if args.compact_tables:
            text = compact_tables(text)
        if args.structure:
            chunks, heading = structure_chunks(text, heading=heading)
        else:
            chunks = [("", c) for c in chunk_text(text)]
        for i, (section, chunk) in enumerate(chunks):
            if args.prefix:
                chunk = f"{doc} · {section}\n{chunk}" if section else f"{doc}\n{chunk}"
            rows.append((doc, page, i, chunk))
    with conn.cursor() as cur:
        cur.executemany(UPSERT, rows)
    print(f"{args.source}: {len(pages)} pages -> {args.target}: {len(rows)} chunks")
