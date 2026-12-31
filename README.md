# Filings Assistant

Answers questions about company filings (10-K, 10-Q, 8-K) from the documents themselves,
cites the pages it used, and says "not found" instead of guessing. Every change is measured
on the public FinanceBench benchmark.

**Status:** M2 - better PDF parsing and a company filter. Next: answer quality, hybrid search and reranking (M3), a SQL route for exact figures (M4).

## Results (M1)

Test split, 100 questions, never used during development.

| Setting | Accuracy | Incorrect | Refused | Gold page in context |
|---|---|---|---|---|
| No retrieval (model memory only) | 0.09 | 0.23 | 0.68 | n/a |
| RAG, search inside the right filing (`within_doc`) | 0.59 | 0.26 | 0.15 | 0.83 |
| RAG, search across all filings (`all`) | 0.55 | 0.27 | 0.18 | 0.74 |

Retrieval adds **+46 to +50 points** over the model's own memory. Searching across all filings
instead of the right one loses the gold page for 9 more questions in 100 (0.83 → 0.74), mostly by
retrieving a different filing, but costs only 4 points of accuracy. With 100 questions, each accuracy
figure has about ±10 points of uncertainty (95%).

The gold page was in the model's context for 83% of questions, but only 59% were answered
correctly: at least a quarter of the questions fail when the answer is written, not when the
page is found. That is where the next milestones focus.

Retrieval alone (dev split, 50 questions, top 5 pages):

| Setting | Recall@5 | MRR |
|---|---|---|
| Search inside the right filing | 0.82 | 0.67 |
| Search across all filings | 0.72 | 0.59 |

## Results (M2)

Test split, 100 questions, search across all filings.

| Setup | Recall@5 | MRR | Accuracy | Incorrect | Refused | Gold page in context |
|---|---|---|---|---|---|---|
| M1: pypdfium2 text, no filter | 0.625 | 0.468 | 0.55 / 0.58 (two runs) | 0.27 / 0.25 | 0.18 / 0.17 | 0.74 |
| M2: Docling text + company filter | 0.66 | 0.492 | 0.60 | 0.29 | 0.11 | 0.79 |

M2 reads the PDFs with Docling, which keeps tables readable, and limits the search to the
company named in the question. Retrieval improved on test. The accuracy difference is within
run-to-run noise: two identical M1 runs changed 13 of 100 verdicts. Structure-aware chunking
was also tried and dropped, because it lowered recall on dev.

To reproduce M2, after the quickstart steps:
`ingest_pages_v2.py`, then `chunk_pages.py --source pages_v2 --target chunks_v2 --compact-tables`,
then `embed_chunks.py --table chunks_v2`. Run the evals with
`--setting company --chunks-table chunks_v2`.

## How it works

```
FinanceBench questions ─► Postgres (questions, fixed dev/test split)
Filing PDFs ─► text per page (pypdfium2) ─► chunks ─► embeddings (Voyage) ─► pgvector + HNSW
Question ─► embed ─► top 20 chunks ─► 8 chunks to the LLM ─► JSON answer + cited pages
                                                           └─► LLM judge vs gold answer
```

1. **Load questions.** The 150 FinanceBench questions go into a `questions` table and are split
   once into 50 dev / 100 test (seed 42). Test is used only at milestones.
2. **Extract pages.** Each filing referenced by a question is converted to text one page at a
   time with pypdfium2 and stored in `pages` (`doc_name`, `page_num`, `text`).
3. **Chunk.** Pages are split into chunks of up to 2,000 characters with 200 characters of
   overlap. A chunk never crosses a page boundary, so every chunk can be cited by page.
4. **Embed.** Chunks are embedded with Voyage `voyage-4` (1,024 dimensions) and stored in a
   pgvector column with an HNSW index (cosine distance).
5. **Retrieve.** The question is embedded and the 20 closest chunks are fetched. Pages are ranked
   by their best chunk. Two settings:
   - `within_doc`: search only the filing the question is about (FinanceBench provides it).
   - `all`: search every filing, so the system must also find the right document.
6. **Answer.** The 8 best chunks go to `gpt-oss-120b` with instructions to use only those
   passages. The reply is strict JSON (answer, final answer, sources, found), validated with
   Pydantic, at temperature 0.
7. **Grade.** An LLM judge compares the final answer with the gold answer (numbers match within
   1% after unit conversion). A "not found" answer is graded `refused` by rule, not by the judge.

## Evaluation notes

- **Judge:** `gpt-oss-20b` on Groq. A hand check of 8 judge-graded test answers
  (5 correct, 3 incorrect) agreed with the judge on 8/8; a small sample, so it rules out gross
  errors, not subtle ones. Limitation: the judge is from the same model family as the answer model and
  may be lenient towards it; a judge from another provider is planned.
- **Providers:** dev answers were generated on Groq, test answers on Cerebras. Same open-weight
  model (`gpt-oss-120b`, low reasoning effort); the provider is recorded in each run file.
- **Leakage fix:** the prompt's format example was originally a FinanceBench gold answer. It was
  replaced with a number that appears nowhere in the dataset before the test runs.
- **Reproducibility:** every run is saved to `runs/` with its full configuration and per-question
  verdicts (question ids only, no FinanceBench text).

## Quickstart

Requires Docker and [uv](https://docs.astral.sh/uv/), plus API keys for Voyage and Groq
(and Cerebras if `ANSWER_PROVIDER=cerebras`).

```bash
cp .env.example .env                       # add your API keys
docker compose up -d                       # Postgres 18 + pgvector; sql/ runs on first start
mkdir -p data/raw
curl -L -o data/raw/financebench_merged.jsonl \
  https://huggingface.co/datasets/PatronusAI/financebench/resolve/main/financebench_merged.jsonl
git clone --depth 1 https://github.com/patronus-ai/financebench data/financebench

uv run python scripts/load_financebench.py   # questions + dev/test split
uv run python scripts/ingest_pages.py        # PDF pages -> text
uv run python scripts/chunk_pages.py         # pages -> chunks
uv run python scripts/embed_chunks.py        # chunks -> embeddings (resumable)

uv run python scripts/ask.py "<your question>" [--doc <doc_name>]
uv run python scripts/eval_retrieval.py --split dev --setting all
uv run python scripts/eval_answers.py --split dev --mode rag --setting all --pause 12

uv run fastapi dev src/filings_assistant/main.py   # http://localhost:8000/health
uv run pytest
```

Every script is idempotent: re-running it skips work already done. `eval_answers.py` saves each
graded question as it goes, so after a rate limit you re-run the same command to continue.

## Stack

Python 3.13 · Postgres 18 + pgvector · psycopg 3 (plain SQL, no ORM) · pypdfium2 ·
Voyage embeddings · gpt-oss via Groq / Cerebras · Pydantic · FastAPI · uv · ruff · pytest

## Data

FinanceBench (Patronus AI) is CC BY-NC 4.0. It is downloaded at setup time and not
redistributed in this repo.