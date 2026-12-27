"""Convert each filing once with Docling and store one Markdown text per page in pages_v2.

Resumable: filings already in pages_v2 are skipped. Use --doc to convert a single filing.
"""

import argparse
import time
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

from filings_assistant.db import connect

PDF_DIR = Path("data/financebench/pdfs")
UPSERT = """INSERT INTO pages_v2 (doc_name, page_num, text) VALUES (%s, %s, %s)
            ON CONFLICT (doc_name, page_num) DO UPDATE SET text = EXCLUDED.text"""

parser = argparse.ArgumentParser()
parser.add_argument("--doc", help="only convert this filing (doc_name); re-converts it if done")
args = parser.parse_args()

# SEC filings have a real text layer, so OCR is not needed (and its model failed to load)
pipeline_options = PdfPipelineOptions(do_ocr=False)
converter = DocumentConverter(
    format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
)

with connect() as conn:
    if args.doc:
        docs = [args.doc]
    else:
        all_docs = [
            r[0] for r in conn.execute("SELECT DISTINCT doc_name FROM questions ORDER BY 1")
        ]
        done = {r[0] for r in conn.execute("SELECT DISTINCT doc_name FROM pages_v2")}
        docs = [d for d in all_docs if d not in done]
        print(f"{len(done)} filings already done, {len(docs)} to go")

    for doc in docs:
        t = time.perf_counter()
        result = converter.convert(PDF_DIR / f"{doc}.pdf")
        document = result.document
        rows = []
        for page_no in sorted(document.pages):  # Docling pages are 1-based
            md = document.export_to_markdown(page_no=page_no)
            rows.append((doc, page_no - 1, md.replace("\x00", "")))  # pages_v2 is 0-based
        with conn.cursor() as cur:
            cur.executemany(UPSERT, rows)
        conn.commit()  # one commit per filing: a crash keeps the filings already done
        print(f"{doc}: {len(rows)} pages in {time.perf_counter() - t:.0f}s")
