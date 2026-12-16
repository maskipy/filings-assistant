import psycopg
from pgvector.psycopg import register_vector
from psycopg_pool import AsyncConnectionPool

from filings_assistant.config import settings

pool = AsyncConnectionPool(settings.database_url, open=False, min_size=1, max_size=5)


def connect() -> psycopg.Connection:
    """Sync connection for scripts, with the vector type registered."""
    conn = psycopg.connect(settings.database_url)
    register_vector(conn)
    return conn
