"""Step 4 multi-case test for get_first_aid."""

from __future__ import annotations

import asyncio

from medagent.tools.get_first_aid import get_first_aid


async def _happy() -> None:
    print("--- happy paths ---")
    for et in ("cardiac", "trauma", "neuro", "general"):
        text = await get_first_aid(et)
        first_line = text.splitlines()[0]
        print(f"  [{et:<8}] {len(text):>3} chars  first line: {first_line[:70]}")


async def _validation() -> None:
    print("--- validation rejects ---")
    for label, et in [
        ("unknown",  "orthopedic"),
        ("empty",    ""),
        ("uppercase","CARDIAC"),
        ("None",     None),
    ]:
        try:
            await get_first_aid(et)
            print(f"  [{label}] FAIL — expected ValueError")
        except ValueError as e:
            print(f"  [{label}] OK  — {e}")
        except Exception as e:
            print(f"  [{label}] FAIL — wrong exception {type(e).__name__}: {e}")


async def main() -> None:
    await _happy()
    print()
    await _validation()


if __name__ == "__main__":
    asyncio.run(main())
