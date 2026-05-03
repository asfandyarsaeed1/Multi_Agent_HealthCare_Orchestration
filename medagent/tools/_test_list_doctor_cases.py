"""Step 18 multi-case test for list_doctor_cases."""

from __future__ import annotations

import asyncio
import os

import asyncpg
from dotenv import find_dotenv, load_dotenv

from medagent.tools.list_doctor_cases import list_doctor_cases

load_dotenv(find_dotenv())


async def _doctor_id(name: str) -> str:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        return str(await conn.fetchval("SELECT id FROM medagent.doctors WHERE name = $1", name))
    finally:
        await conn.close()


async def _happy() -> None:
    print("--- happy paths ---")

    ahmed_id = await _doctor_id("Dr. Ahmed Khan")
    cases = await list_doctor_cases(ahmed_id)
    print(f"\n  [Dr. Ahmed Khan] {len(cases)} case(s)")
    for i, c in enumerate(cases):
        print(
            f"    {i+1}. [{c['status_of_visit']:<11}] {c['emergency_type']:<8} {c['urgency']:<8} "
            f"patient={c['patient_name']:<12} area={c['patient_area']:<5} "
            f"created={c['created_at'][:19]}"
        )

    # Verify ordering: pending should come first, then in_progress, then others
    statuses = [c["status_of_visit"] for c in cases]
    pending_indices = [i for i, s in enumerate(statuses) if s == "pending"]
    other_indices = [i for i, s in enumerate(statuses) if s != "pending"]
    if pending_indices and other_indices:
        if max(pending_indices) > min(other_indices):
            print("    [FAIL] pending cases not before others")
        else:
            print("    [OK] ordering: pending before non-pending")
    else:
        print("    [OK] ordering trivially correct (all same bucket)")

    sara_id = await _doctor_id("Dr. Sara Malik")
    sara_cases = await list_doctor_cases(sara_id)
    print(f"\n  [Dr. Sara Malik] {len(sara_cases)} case(s) (expect 0 — never assigned)")


async def _validation() -> None:
    print("\n--- validation rejects ---")
    for label, value in [
        ("not a uuid",        "not-a-uuid"),
        ("empty string",      ""),
        ("None",              None),
        ("integer",           12345),
    ]:
        try:
            await list_doctor_cases(value)  # type: ignore[arg-type]
            print(f"  [{label}] FAIL — expected ValueError")
        except ValueError as e:
            print(f"  [{label}] OK — {e}")
        except Exception as e:
            print(f"  [{label}] FAIL — wrong exception {type(e).__name__}: {e}")


async def main() -> None:
    await _happy()
    await _validation()


if __name__ == "__main__":
    asyncio.run(main())
