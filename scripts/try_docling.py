"""Compare Docling with the current pypdfium2 text on a few known pages."""

import sys
import time
from pathlib import Path

from docling.document_converter import DocumentConverter

from filings_assistant.db import connect

PDF_DIR = Path("data/financebench/pdfs")
OUT = Path("data/docling")
OUT.mkdir(parents=True, exist_ok=True)

t0 = time.perf_counter()
converter = DocumentConverter()
print(f"converter ready in {time.perf_counter() - t0:.1f}s")

with connect() as conn:
    for arg in sys.argv[1:]:
        doc, page = arg.rsplit(":", 1)
        page = int(page)
        t = time.perf_counter()
        # Docling's page_range is 1-based and inclusive; our page_num is 0-based
        result = converter.convert(PDF_DIR / f"{doc}.pdf", page_range=(page + 1, page + 1))
        md = result.document.export_to_markdown()
        seconds = time.perf_counter() - t

        old = conn.execute(
            "SELECT text FROM pages WHERE doc_name = %s AND page_num = %s", (doc, page)
        ).fetchone()[0]
        (OUT / f"{doc}_p{page}_docling.md").write_text(md)
        (OUT / f"{doc}_p{page}_pypdfium2.txt").write_text(old)
        print(f"{doc} p{page}: {seconds:.1f}s, docling {len(md)} chars, pypdfium2 {len(old)} chars")
