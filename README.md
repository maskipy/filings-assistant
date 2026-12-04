# Filings Assistant

Answers questions about company filings with **numbers from a database and explanations
from the documents**, cites every source (page or SQL), and says "not found" instead of
guessing. Accuracy is measured on the public FinanceBench benchmark.

**Status:** M0 (skeleton). 

## Quickstart
Requires Docker and [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env
docker compose up -d                      # Postgres 18 + pgvector
mkdir -p data/raw
curl -L -o data/raw/financebench_merged.jsonl \
  https://huggingface.co/datasets/PatronusAI/financebench/resolve/main/financebench_merged.jsonl
git clone --depth 1 https://github.com/patronus-ai/financebench data/financebench
uv run python scripts/load_financebench.py
uv run fastapi dev src/filings_assistant/main.py   # http://localhost:8000/health
uv run pytest
```

## Evaluation setup
- FinanceBench open sample: 150 questions, split 50 dev / 100 test (fixed seed, test used only at milestones)
- Retrieval scored against gold evidence pages; answers scored against gold answers
- A no-retrieval baseline is reported to expose model memorization


## Data
FinanceBench (Patronus AI) is CC BY-NC 4.0. It is downloaded at setup time and not
redistributed in this repo.