"""List the wrong answers of an answers run with a first-guess failure type, for manual labelling.

Writes two files to data/ (git-ignored, because they contain FinanceBench text):
  data/failures_<run>.md   one section per question: question, gold, model answer, pages, hint
  data/failures_<run>.tsv  id, verdict, gold_seen, hint, label (empty: fill it in by hand)

The hint is only a starting point. Retrieval is re-run (one Voyage call per question) to show
whether the right filing and page were in the 8 chunks the model saw.
"""

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from filings_assistant.answer import CONTEXT_CHUNKS
from filings_assistant.db import connect
from filings_assistant.retrieve import search_chunks, top_pages

parser = argparse.ArgumentParser()
parser.add_argument("run", type=Path, help="a runs/*_answers_*.json file")
args = parser.parse_args()

run = json.loads(args.run.read_text())
setting = run["config"]["setting"]
wrong = [r for r in run["results"] if r["verdict"] not in ("correct", "error")]

QUESTION = """SELECT question, answer, doc_name, doc_period, question_type, evidence
              FROM questions WHERE id = %s"""
UNITS = re.compile(r"\b(million|billion|thousand|%|percent)\b", re.IGNORECASE)


def hint(r: dict, doc: str, seen: list) -> str:
    seen_docs = {d for d, _ in seen}
    if r["verdict"] == "refused":
        return "strict prompt?" if r["gold_seen"] else "wrong chunk (refused)"
    if not r["gold_seen"]:
        return "wrong chunk: page (B)" if doc in seen_docs else "wrong chunk: filing (A)"
    return "review: table / calculation / fiscal year / format / distractor / judge error"


stem = args.run.stem
md_path, tsv_path = Path(f"data/failures_{stem}.md"), Path(f"data/failures_{stem}.tsv")
md_path.parent.mkdir(exist_ok=True)
md = [f"# Failures in {args.run.name} ({len(wrong)} of {len(run['results'])})\n"]
rows = []

with connect() as conn:
    for r in wrong:
        question, gold, doc, period, qtype, evidence = conn.execute(QUESTION, (r["id"],)).fetchone()
        scope = doc if setting == "within_doc" else None
        hits = search_chunks(conn, question, n=20, doc_name=scope)
        seen = top_pages(hits[:CONTEXT_CHUNKS], k=CONTEXT_CHUNKS)
        gold_pages = sorted({(e["doc_name"], e["evidence_page_num"]) for e in evidence})
        h = hint(r, doc, seen)
        extra = []
        if UNITS.search(gold) and not UNITS.search(r["final"]):
            extra.append("gold has units, answer doesn't → format?")
        if re.search(r"\bFY ?\d{2,4}\b", question):
            extra.append(f"fiscal-year question, doc_period={period} → check the year")

        md += [
            f"## {r['id']} · {r['verdict']} · hint: {h}",
            f"- **Question** ({qtype}): {question}",
            f"- **Gold:** {gold}",
            f"- **Model final:** {r['final']}",
            f"- **Judge reason:** {r['reason']}",
            f"- **Gold pages:** {gold_pages}",
            f"- **Pages seen (now):** {seen}",
            f"- **Cited:** {r.get('cited_pages')}",
            *[f"- ⚠️ {x}" for x in extra],
            f'- Check: `uv run python scripts/ask.py "<question>" --doc {doc}`',
            "",
        ]
        rows.append([r["id"], r["verdict"], r["gold_seen"], h, ""])
        print(f"{r['id']}  {r['verdict']:9} {h}")

md_path.write_text("\n".join(md))
with tsv_path.open("w", newline="") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["id", "verdict", "gold_seen", "hint", "label"])
    w.writerows(rows)

print("\nHints:")
for name, n in Counter(row[3] for row in rows).most_common():
    print(f"  {n:2}  {name}")
print(f"\nwrote {md_path} and {tsv_path}")
