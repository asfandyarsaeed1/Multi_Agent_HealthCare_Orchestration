"""Step 6 multi-case test for save_case."""

from __future__ import annotations

import asyncio
import os

import asyncpg
from dotenv import find_dotenv, load_dotenv

from medagent.tools.save_case import save_case

load_dotenv(find_dotenv())


async def _fetch_seed_ids() -> tuple[str, str]:
    """Pick an existing patient id and an existing doctor id from the DB."""
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        pid = await conn.fetchval("SELECT id FROM medagent.patients ORDER BY created_at LIMIT 1")
        did = await conn.fetchval(
            "SELECT id FROM medagent.doctors WHERE name = 'Dr. Ahmed Khan'"
        )
        return str(pid), str(did)
    finally:
        await conn.close()


async def _count() -> int:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        return await conn.fetchval("SELECT count(*) FROM medagent.cases")
    finally:
        await conn.close()


async def main() -> None:
    pid, did = await _fetch_seed_ids()
    print(f"using patient_id={pid}  doctor_id={did}\n")

    print("--- happy paths ---")
    n0 = await _count()
    print(f"  cases count before: {n0}")
    r1 = await save_case(
        patient_id=pid,
        message="My father has chest pain",
        emergency_type="cardiac",
        urgency="critical",
        agent_advice="Help patient sit upright. Loosen clothing. Do NOT give food or water.",
    )
    print(f"  [1 minimal (no doctor)] {r1}")
    r2 = await save_case(
        patient_id=pid,
        message="Fell down stairs, arm bleeding",
        emergency_type="trauma",
        urgency="moderate",
        agent_advice="Apply gentle pressure. Do not move the patient.",
        doctor_id=did,
    )
    print(f"  [2 full (with doctor)] {r2}")
    n1 = await _count()
    print(f"  cases count after: {n1}  (delta={n1-n0})")

    print("\n--- validation rejects (no DB write) ---")
    n_before = await _count()
    cases = [
        ("bad patient_id", dict(patient_id="not-a-uuid", message="m", emergency_type="cardiac", urgency="low", agent_advice="a")),
        ("missing patient_id", dict(patient_id=None, message="m", emergency_type="cardiac", urgency="low", agent_advice="a")),
        ("bad emergency_type", dict(patient_id=pid, message="m", emergency_type="ortho", urgency="low", agent_advice="a")),
        ("bad urgency", dict(patient_id=pid, message="m", emergency_type="cardiac", urgency="urgent", agent_advice="a")),
        ("empty message", dict(patient_id=pid, message="   ", emergency_type="cardiac", urgency="low", agent_advice="a")),
        ("empty advice", dict(patient_id=pid, message="m", emergency_type="cardiac", urgency="low", agent_advice="")),
        ("bad doctor_id", dict(patient_id=pid, message="m", emergency_type="cardiac", urgency="low", agent_advice="a", doctor_id="bad")),
    ]
    for label, kw in cases:
        try:
            await save_case(**kw)
            print(f"  [{label}] FAIL — expected ValueError")
        except ValueError as e:
            print(f"  [{label}] OK  — {e}")
        except Exception as e:
            print(f"  [{label}] FAIL — wrong exception {type(e).__name__}: {e}")
    n_after = await _count()
    print(f"  cases count after: {n_after}  (should equal before={n_before})")


if __name__ == "__main__":
    asyncio.run(main())
