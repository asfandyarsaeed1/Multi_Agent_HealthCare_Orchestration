"""One-shot: smoke-test connection, apply schema.sql + seed.sql, print counts.

Run: uv run python -m medagent.db._apply
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import asyncpg
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())

HERE = Path(__file__).parent
SCHEMA_SQL = (HERE / "schema.sql").read_text(encoding="utf-8")
SEED_SQL = (HERE / "seed.sql").read_text(encoding="utf-8")


async def main() -> None:
    url = os.environ["DATABASE_URL"]
    schema = os.getenv("DB_SCHEMA", "medagent")
    print(f"[connect] {url.split('@')[-1].split('?')[0]}  schema={schema}")

    conn = await asyncpg.connect(url)
    try:
        ping = await conn.fetchval("SELECT 1")
        print(f"[ping] SELECT 1 -> {ping}")

        print("[apply] schema.sql ...")
        await conn.execute(SCHEMA_SQL)

        print("[apply] seed.sql ...")
        await conn.execute(SEED_SQL)

        print("[counts]")
        for table in ("patients", "doctors", "doctor_schedules", "first_aid_protocols", "cases"):
            n = await conn.fetchval(f"SELECT count(*) FROM {schema}.{table}")
            print(f"  {table:<22} {n}")
    finally:
        await conn.close()
    print("[done]")


if __name__ == "__main__":
    asyncio.run(main())
