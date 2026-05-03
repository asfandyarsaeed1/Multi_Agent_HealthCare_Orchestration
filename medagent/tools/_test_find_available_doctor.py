"""Step 5 multi-case test for find_available_doctor.

Exercises exact match, area fallback, schedule fallback, no-match, and validation rejects.
"""

from __future__ import annotations

import asyncio
from datetime import datetime

from medagent.tools.find_available_doctor import PAK_TZ, find_available_doctor


def _short(d: dict) -> str:
    if not d:
        return "{} (no doctor)"
    return (
        f"{d['name']} ({d['specialty']}, {d['area']}) "
        f"matched_area={d['matched_area']} matched_schedule={d['matched_schedule']}"
    )


async def _happy() -> None:
    print(f"--- happy paths (now in Asia/Karachi: {datetime.now(PAK_TZ)}) ---")
    print("  [1 cardio + F-7 (exact)        ]", _short(await find_available_doctor("cardiology", "F-7")))
    print("  [2 trauma  + F-8 (exact)       ]", _short(await find_available_doctor("trauma", "F-8")))
    print("  [3 cardio + I-8 (no cardio I-8)]", _short(await find_available_doctor("cardiology", "I-8")))
    print("  [4 neuro  + F-7 (no neuro F-7) ]", _short(await find_available_doctor("neuro", "F-7")))
    print("  [5 general + Z-99 (unknown area)]", _short(await find_available_doctor("general", "Z-99")))


async def _validation() -> None:
    print("\n--- validation rejects ---")
    for label, args in [
        ("bad specialty",    ("orthopedic", "F-7")),
        ("uppercase",        ("CARDIOLOGY", "F-7")),
        ("empty area",       ("cardiology", "")),
        ("None specialty",   (None, "F-7")),
    ]:
        try:
            await find_available_doctor(*args)
            print(f"  [{label}] FAIL — expected ValueError")
        except ValueError as e:
            print(f"  [{label}] OK  — {e}")
        except Exception as e:
            print(f"  [{label}] FAIL — wrong exception {type(e).__name__}: {e}")


async def main() -> None:
    await _happy()
    await _validation()


if __name__ == "__main__":
    asyncio.run(main())
