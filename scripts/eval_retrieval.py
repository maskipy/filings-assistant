"""Score retrieval on FinanceBench questions and save the run to runs/."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from filings_assistant import chunking, embed
from filings_assistant.db import connect
from filings_assistant.filters import filings_for
from filings_assistant.metrics import recall_at_k, reciprocal_rank
from filings_assistant.retrieve import rerank, search_chunks, top_pages

parser = argparse.ArgumentParser()
parser.add_argument("--split", choices=["dev", "test"], default="dev")
parser.add_argument("--setting", choices=["all", "within_doc", "company"], default="all")
parser.add_argument("--only-doc", help="only score questions about this filing")
parser.add_argument("--k", type=int, default=5, help="pages kept")
parser.add_argument("--n", type=int, default=20, help="chunks fetched before merging into pages")
parser.add_argument("--chunks-table", default="chunks", help="chunks table to search")
parser.add_argument("--rerank", action="store_true", help="reorder the hits with the reranker")
args = parser.parse_args()

QUESTIONS = """SELECT id, doc_name, question, evidence FROM questions
               WHERE split = %(split)s AND (%(doc)s::text IS NULL OR doc_name = %(doc)s)
               ORDER BY id"""

with connect() as conn:
    questions = conn.execute(QUESTIONS, {"split": args.split, "doc": args.only_doc}).fetchall()
    if not questions:
        raise SystemExit("no questions match")
    all_docs = [d for (d,) in conn.execute("SELECT DISTINCT doc_name FROM pages ORDER BY 1")]
    exact = conn.execute("SHOW enable_indexscan").fetchone()[0] == "off"
    results = []
    for qid, doc, question, evidence in questions:
        gold = {(e["doc_name"], e["evidence_page_num"]) for e in evidence}
        scope = doc if args.setting == "within_doc" else None
        docs = filings_for(question, all_docs) if args.setting == "company" else None
        hits = search_chunks(
            conn, question, n=args.n, doc_name=scope, table=args.chunks_table, docs=docs
        )
        if args.rerank:
            hits = rerank(question, hits)
        ranked = top_pages(hits, k=args.k)
        results.append(
            {
                "id": qid,
                "gold": sorted(gold),
                "ranked": ranked,
                "recall": recall_at_k(ranked, gold, args.k),
                "rr": reciprocal_rank(ranked, gold),
                "filter": docs,
            }
        )

n = len(results)
summary = {
    "questions": n,
    f"recall@{args.k}": round(sum(r["recall"] for r in results) / n, 3),
    f"mrr@{args.k}": round(sum(r["rr"] for r in results) / n, 3),
}
config = {
    "split": args.split,
    "setting": args.setting,
    "only_doc": args.only_doc,
    "k": args.k,
    "n_chunks": args.n,
    "chunks_table": args.chunks_table,
    "exact_search": exact,
    "embed_model": embed.MODEL,
    "dim": embed.DIM,
    "chunk_size": chunking.CHUNK_SIZE,
    "overlap": chunking.OVERLAP,
    "rerank_model": embed.RERANK_MODEL if args.rerank else None,
}
now = datetime.now(UTC)
run = {
    "kind": "retrieval",
    "date": now.isoformat(timespec="seconds"),
    "config": config,
    "summary": summary,
    "results": results,
}

out = Path("runs") / f"{now:%Y%m%d-%H%M%S}_retrieval_{args.split}_{args.setting}.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(run, indent=2))

print(json.dumps(summary, indent=2))
print(f"saved {out}")
for r in results:
    if r["recall"] == 0:
        print(f"MISS {r['id']}: gold={r['gold']} ranked={r['ranked']}")
