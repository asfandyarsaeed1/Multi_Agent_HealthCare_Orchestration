"""Helper: register a doctor's Discord user ID into the doctors table.

Usage:
  uv run python -m medagent.tools._register_discord <email> <discord_user_id>

Example:
  uv run python -m medagent.tools._register_discord ahmed.khan@medagent.test 123456789012345678

How to find a Discord user ID:
  Discord User Settings -> Advanced -> Developer Mode = ON
  Right-click any user (yourself works) -> Copy User ID -> 17-19 digit number
"""

from __future__ import annotations

import asyncio
import os
import re
import sys

import asyncpg
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())

_DISCORD_USER_ID_RE = re.compile(r"^\d{17,20}$")


async def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: uv run python -m medagent.tools._register_discord <email> <discord_user_id>")
        sys.exit(2)

    email, discord_user_id = sys.argv[1].lower(), sys.argv[2]
    if not _DISCORD_USER_ID_RE.match(discord_user_id):
        print(f"ERROR: Discord user ID should be 17-20 digits, got {discord_user_id!r}")
        sys.exit(2)

    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        row = await conn.fetchrow(
            "UPDATE medagent.doctors SET discord_user_id = $1 WHERE lower(email) = $2 "
            "RETURNING name, email, discord_user_id",
            discord_user_id, email,
        )
    finally:
        await conn.close()

    if row is None:
        print(f"ERROR: no doctor with email={email!r}")
        sys.exit(1)

    print(f"OK — registered {row['name']} ({row['email']}) -> discord_user_id={row['discord_user_id']}")


if __name__ == "__main__":
    asyncio.run(main())
