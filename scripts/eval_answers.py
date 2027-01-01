"""Answer FinanceBench questions, grade them with an LLM judge, and save the run to runs/.

Resumable: each finished question is saved to runs/scratch/, and a re-run skips it.
"""

import argparse
import json
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from filings_assistant import chunking, embed, generate
from filings_assistant.answer import CONTEXT_CHUNKS, answer_question, answer_without_context
from filings_assistant.db import connect
from filings_assistant.filters import filings_for
from filings_assistant.grading import grade
from filings_assistant.retrieve import rerank, search_chunks, top_pages

parser = argparse.ArgumentParser()
parser.add_argument("--split", choices=["dev", "test"], default="dev")
parser.add_argument("--mode", choices=["rag", "no_retrieval"], default="rag")
parser.add_argument("--setting", choices=["all", "within_doc", "company"], default="all")
parser.add_argument("--chunks-table", default="chunks", help="chunks table to search")
parser.add_argument("--pause", type=float, default=0)
parser.add_argument("--rerank", action="store_true", help="rerank the hits before answering")
args = parser.parse_args()

QUESTIONS = (
    "SELECT id, doc_name, question, answer, evidence FROM questions WHERE split = %s ORDER BY id"
)
REFUSED = {"verdict": "refused", "reason": "answer model returned not found"}

name = (
    f"{args.split}_{args.mode}_{args.setting}_{args.chunks_table}"  # one progress file per config
)
if args.rerank:
    name += "_rerank"
progress = Path("runs/scratch") / f"answers_{name}.jsonl"
progress.parent.mkdir(parents=True, exist_ok=True)
done = {}
if progress.exists():
    for line in progress.read_text().splitlines():
        row = json.loads(line)
        done[row["id"]] = row

with connect() as conn:
    questions = conn.execute(QUESTIONS, (args.split,)).fetchall()
    all_docs = [d for (d,) in conn.execute("SELECT DISTINCT doc_name FROM pages ORDER BY 1")]
    exact = conn.execute("SHOW enable_indexscan").fetchone()[0] == "off"
    results = []
    for i, (qid, doc, question, reference, evidence) in enumerate(questions, start=1):
        if qid in done:
            r = done[qid]
            if not r["found"]:  # same rule for rows graded before it existed
                r |= REFUSED
            results.append(r)
            continue
        gold = {(e["doc_name"], e["evidence_page_num"]) for e in evidence}
        row = {"id": qid}
        try:
            if args.mode == "rag":
                scope = doc if args.setting == "within_doc" else None
                docs = filings_for(question, all_docs) if args.setting == "company" else None
                hits = search_chunks(
                    conn,
                    question,
                    n=100 if args.rerank else 20,
                    doc_name=scope,
                    table=args.chunks_table,
                    docs=docs,
                )
                if args.rerank:
                    hits = rerank(question, hits)
                out = answer_question(question, hits)
                seen = top_pages(hits[:CONTEXT_CHUNKS], k=CONTEXT_CHUNKS)
                row["gold_seen"] = bool(gold & set(seen))
                row["cited_pages"] = out["cited_pages"]
            else:
                out = answer_without_context(question)
            if out["found"]:
                verdict = grade(question, reference, out["final"], out["answer"])
            else:  # rule, not judge: "not found" is a refusal by definition
                verdict = REFUSED
            row |= {
                "final": out["final"],
                "answer": out["answer"],
                "found": out["found"],
                **verdict,
            }
            with progress.open("a") as f:  # saved right away: a crash later loses nothing
                f.write(json.dumps(row) + "\n")
        except Exception as exc:  # one failure must not kill the run
            row |= {"verdict": "error", "reason": f"{type(exc).__name__}: {str(exc)[:500]}"}
        results.append(row)
        print(
            f"[{i}/{len(questions)}] {qid} {row['verdict']:9}  "
            f"final={row.get('final', '')!r}  gold={reference[:60]!r}"
        )
        if row["verdict"] == "error":
            print(f"    reason: {row['reason']}")
        time.sleep(args.pause)

n = len(results)
counts = Counter(r["verdict"] for r in results)
summary = {
    "questions": n,
    "accuracy": round(counts["correct"] / n, 3),
    "incorrect": round(counts["incorrect"] / n, 3),
    "refused": round(counts["refused"] / n, 3),
    "errors": counts["error"],
}
if args.mode == "rag":
    graded = [r for r in results if r["verdict"] != "error"]
    summary["gold_seen"] = round(sum(r["gold_seen"] for r in graded) / max(len(graded), 1), 3)

config = {
    "split": args.split,
    "mode": args.mode,
    "setting": args.setting,
    "chunks_table": args.chunks_table,
    "exact_search": exact,
    "answer_provider": generate.ANSWER_PROVIDER,
    "answer_model": generate.ANSWER_MODEL,
    "answer_effort": generate.ANSWER_EFFORT,
    "judge_model": generate.JUDGE_MODEL,
    "context_chunks": CONTEXT_CHUNKS,
    "embed_model": embed.MODEL,
    "chunk_size": chunking.CHUNK_SIZE,
    "overlap": chunking.OVERLAP,
    "rerank_model": embed.RERANK_MODEL if args.rerank else None,
}
print(json.dumps(summary, indent=2))
if counts["error"]:
    print(f"{counts['error']} errors: re-run the same command to retry only those.")
else:
    now = datetime.now(UTC)
    run = {
        "kind": "answers",
        "date": now.isoformat(timespec="seconds"),
        "config": config,
        "summary": summary,
        "results": results,
    }
    out_path = Path("runs") / f"{now:%Y%m%d-%H%M%S}_answers_{name}.json"
    out_path.write_text(json.dumps(run, indent=2))
    progress.unlink()  # the run is complete: remove the progress file
    print(f"saved {out_path}")
