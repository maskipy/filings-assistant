"""Show retrieval misses from a run file: the gold page next to the top-ranked page."""

import argparse
import json
from pathlib import Path

from filings_assistant.db import connect

parser = argparse.ArgumentParser()
parser.add_argument("run", help="path to a retrieval run JSON in runs/")
parser.add_argument("--chars", type=int, default=500, help="characters of page text to show")
args = parser.parse_args()

run = json.loads(Path(args.run).read_text())
misses = [r for r in run["results"] if r["recall"] == 0]
PAGE = "SELECT text FROM pages WHERE doc_name = %s AND page_num = %s"

with connect() as conn:
    for r in misses:
        question = conn.execute(
            "SELECT question FROM questions WHERE id = %s", (r["id"],)
        ).fetchone()[0]
        gold_doc, gold_page = r["gold"][0]
        top_doc, top_page = r["ranked"][0]
        gold_text = conn.execute(PAGE, (gold_doc, gold_page)).fetchone()[0]
        top_text = conn.execute(PAGE, (top_doc, top_page)).fetchone()[0]
        kind = "A (other filing)" if top_doc != gold_doc else "B (same filing)"
        print("=" * 80)
        print(f"{r['id']}  type {kind}")
        print(f"Q: {question}")
        print(f"\n--- GOLD {gold_doc} p.{gold_page} ---\n{gold_text[: args.chars]}")
        print(f"\n--- TOP-1 {top_doc} p.{top_page} ---\n{top_text[: args.chars]}")
