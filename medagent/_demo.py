"""Demo runner. Edit the args or pass on the CLI.

Examples:
  uv run python -m medagent._demo
  uv run python -m medagent._demo "I am Bilal, CNIC 11111-2222222-3, in I-8, fell on stairs, arm bleeding" "+923009995555"
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys

# Force UTF-8 stdout on Windows so em-dashes and emoji in agent advice don't crash PowerShell.
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from medagent.runner import run_agent


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    message = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "I am Hina, CNIC 35202-9999999-1, in G-9, severe headache and dizziness"
    )
    phone = sys.argv[2] if len(sys.argv) > 2 else "+923051110001"

    print(f"\n>> message: {message}\n>> phone:   {phone}\n")
    result = await run_agent(message, phone)
    print("\n=== run_agent returned ===")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
