"""One-shot: verify the 5 demo doctor rows have working argon2 logins."""

from __future__ import annotations

import asyncio
import os

import asyncpg
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())


async def main() -> None:
    ph = PasswordHasher()
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        rows = await conn.fetch(
            "SELECT name, email, password_hash, telegram_chat_id "
            "FROM medagent.doctors ORDER BY name"
        )
        print("--- demo logins (password=demo1234) ---")
        for r in rows:
            try:
                ok = ph.verify(r["password_hash"], "demo1234")
            except Exception:
                ok = False
            print(f"  {r['email']:<28} verify_ok={ok}  tg_chat_id={r['telegram_chat_id']}")

        print("\n--- wrong-password rejection ---")
        try:
            ph.verify(rows[0]["password_hash"], "wrong-password")
            print("  FAIL — accepted wrong password")
        except VerifyMismatchError:
            print("  OK  — argon2 rejected wrong password")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
