"""Extract every page of the filings used by the questions into the pages table."""

from pathlib import Path

import psycopg
import pypdfium2 as pdfium

from filings_assistant.config import settings

PDF_DIR = Path("data/financebench/pdfs")
UPSERT = """INSERT INTO pages (doc_name, page_num, text) VALUES (%s, %s, %s)
            ON CONFLICT (doc_name, page_num) DO UPDATE SET text = EXCLUDED.text"""

with psycopg.connect(settings.database_url) as conn:
    docs = [r[0] for r in conn.execute("SELECT DISTINCT doc_name FROM questions ORDER BY 1")]
    missing = [d for d in docs if not (PDF_DIR / f"{d}.pdf").exists()]
    if missing:
        raise SystemExit(f"missing PDFs: {missing}")

    for doc in docs:
        pdf = pdfium.PdfDocument(PDF_DIR / f"{doc}.pdf")
        rows = []
        for i in range(len(pdf)):
            text = pdf[i].get_textpage().get_text_range()
            rows.append((doc, i, text.replace("\x00", "")))  # Postgres rejects NUL bytes
        with conn.cursor() as cur:
            cur.executemany(UPSERT, rows)
        conn.commit()  # one commit per filing: a crash keeps the filings already done
        print(f"{doc}: {len(rows)} pages")
