from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from filings_assistant.db import pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    await pool.open()  # on startup
    yield
    await pool.close()  # on shutdown


app = FastAPI(title="Filings Assistant", lifespan=lifespan)


@app.get("/health")
async def health() -> dict:
    try:
        async with pool.connection() as conn:
            cur = await conn.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
            row = await cur.fetchone()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    return {"status": "ok", "pgvector": row[0] if row else None}
