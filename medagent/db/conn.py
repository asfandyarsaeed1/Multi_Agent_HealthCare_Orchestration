"""asyncpg pool helper for MED_Agent.

Singleton pool keyed off DATABASE_URL. Each new connection runs a tiny init
hook that pins the search_path to the schema in DB_SCHEMA (default `medagent`),
so tools can write `SELECT * FROM doctors` without qualifying the schema.

Migrating to Supabase later = change DATABASE_URL only. No code change.
"""

from __future__ import annotations

import logging
import os

import asyncpg
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

_pool: asyncpg.Pool | None = None


async def _setup_conn(conn: asyncpg.Connection) -> None:
    # `setup` runs on every acquire, after the pool's DISCARD ALL reset.
    # `init` would only run once at creation and get wiped on first release.
    schema = os.getenv("DB_SCHEMA", "medagent")
    await conn.execute(f'SET search_path TO "{schema}", public')


async def get_pool() -> asyncpg.Pool:
    """Return a singleton asyncpg pool. Lazy-initialised on first call."""
    global _pool
    if _pool is None:
        url = os.getenv("DATABASE_URL")
        if not url:
            raise RuntimeError("DATABASE_URL not set in .env")
        _pool = await asyncpg.create_pool(
            dsn=url,
            min_size=1,
            max_size=5,
            setup=_setup_conn,
        )
        # SSL is controlled via DATABASE_URL ?sslmode=disable (libpq-style).
        # Don't pass ssl=False as kwarg — it conflicts with the DSN parser on Windows.
        logger.info("DB pool created (schema=%s)", os.getenv("DB_SCHEMA", "medagent"))
    return _pool


async def close_pool() -> None:
    """Close the pool. Call on app shutdown."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
        logger.info("DB pool closed")
