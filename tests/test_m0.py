import psycopg
from fastapi.testclient import TestClient

from filings_assistant.config import settings
from filings_assistant.main import app


def test_health_ok():
    with TestClient(app) as client:
        r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["pgvector"]


def test_questions_loaded_with_fixed_split():
    with psycopg.connect(settings.database_url) as conn:
        counts = dict(
            conn.execute("SELECT split, count(*) FROM questions GROUP BY split").fetchall()
        )
    assert counts == {"dev": 50, "test": 100}
