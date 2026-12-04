from psycopg_pool import AsyncConnectionPool

from filings_assistant.config import settings

pool = AsyncConnectionPool(settings.database_url, open=False, min_size=1, max_size=5)
