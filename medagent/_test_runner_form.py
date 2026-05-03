"""Step 17 test for run_agent_form (web entry point, skips intake_agent)."""

from __future__ import annotations

import asyncio
import logging
import os

import asyncpg
from dotenv import find_dotenv, load_dotenv

from medagent.runner import run_agent_form

load_dotenv(find_dotenv())


async def _count_cases() -> int:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        return await conn.fetchval("SELECT count(*) FROM medagent.cases")
    finally:
        await conn.close()


async def _happy() -> None:
    print("--- happy paths ---")
    n0 = await _count_cases()
    print(f"  cases before: {n0}")

    res = await run_agent_form(
        name="Asfandyar",
        cnic="35202-1234567-1",
        phone="+923129677783",
        area="F-7",
        issue="severe chest pain and shortness of breath",
    )
    print(f"  [form -> cardiac] doctor_assigned={res['doctor_assigned']}")
    print(f"                    case_id={res['case_id']}")
    print(f"                    is_new_patient={res['is_new_patient']}")
    assert set(res) == {
        "response", "emergency_type", "urgency", "doctor_assigned", "disclaimer",
        "case_id", "patient_id", "is_new_patient", "doctor_phone",
        "doctor_specialty", "first_aid",
    }, f"missing keys: {sorted(set(res))}"
    print("  [OK] all 11 keys present")

    n1 = await _count_cases()
    print(f"  cases after:  {n1}  (delta={n1-n0})")


async def _validation() -> None:
    print("\n--- validation rejects ---")
    base = dict(
        name="Asfandyar", cnic="35202-1234567-1", phone="+923129677783",
        area="F-7", issue="chest pain",
    )
    overrides = [
        ("bad phone",  {"phone": "923129677783"}),
        ("bad cnic",   {"cnic": "12345"}),
        ("empty name", {"name": "  "}),
        ("empty area", {"area": ""}),
        ("empty issue",{"issue": ""}),
    ]
    for label, ovr in overrides:
        kw = {**base, **ovr}
        try:
            await run_agent_form(**kw)
            print(f"  [{label}] FAIL — expected ValueError")
        except ValueError as e:
            print(f"  [{label}] OK — {e}")
        except Exception as e:
            print(f"  [{label}] FAIL — wrong exception {type(e).__name__}: {e}")


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    await _happy()
    await _validation()


if __name__ == "__main__":
    asyncio.run(main())
