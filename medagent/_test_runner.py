"""Step 11 end-to-end test: run_agent() over 2 representative messages + 2 validation rejects."""

from __future__ import annotations

import asyncio
import logging
import os

import asyncpg
from dotenv import find_dotenv, load_dotenv

from medagent.runner import run_agent

load_dotenv(find_dotenv())


async def _table_counts() -> dict:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        return {
            "patients": await conn.fetchval("SELECT count(*) FROM medagent.patients"),
            "cases": await conn.fetchval("SELECT count(*) FROM medagent.cases"),
        }
    finally:
        await conn.close()


def _print_dict(label: str, d: dict) -> None:
    print(f"\n[{label}] returned dict ({len(d)} keys):")
    for k in (
        "emergency_type", "urgency", "doctor_assigned", "doctor_specialty",
        "doctor_phone", "patient_id", "is_new_patient", "case_id"
    ):
        print(f"  {k:<18} {d.get(k)}")
    print(f"  response (first 200 chars): {d['response'][:200]}")


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    print("=== before ===", await _table_counts())

    # Case A: full intake, brand-new patient (use a fresh phone to test is_new=True)
    res_a = await run_agent(
        message="I'm Asfand, CNIC 35202-1234567-1, in F-7, my chest hurts badly",
        patient_phone="+923211000111",
    )
    _print_dict("A new patient cardiac F-7", res_a)
    assert set(res_a) == {
        "response", "emergency_type", "urgency", "doctor_assigned", "disclaimer",
        "case_id", "patient_id", "is_new_patient", "doctor_phone",
        "doctor_specialty", "first_aid",
    }, f"missing keys: {set(res_a)}"
    print("  [OK] all 11 keys present")

    # Case B: existing patient (Ali from Step 3 test), partial info (just symptom)
    res_b = await run_agent(
        message="Headache and feeling dizzy",
        patient_phone="+923009998877",
    )
    _print_dict("B returning patient", res_b)
    assert res_b["is_new_patient"] is False, "should be returning patient"
    print("  [OK] is_new_patient=False for existing phone")

    print("\n=== after ===", await _table_counts())

    print("\n--- validation rejects ---")
    for label, kw in [
        ("empty message", dict(message="", patient_phone="+923211000111")),
        ("bad phone",     dict(message="chest pain", patient_phone="bad")),
    ]:
        try:
            await run_agent(**kw)
            print(f"  [{label}] FAIL — expected ValueError")
        except ValueError as e:
            print(f"  [{label}] OK  — {e}")
        except Exception as e:
            print(f"  [{label}] FAIL — wrong exception {type(e).__name__}: {e}")


if __name__ == "__main__":
    asyncio.run(main())
