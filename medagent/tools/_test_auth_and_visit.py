"""Step 16 multi-case test for auth_doctor + update_case_visit.

Setup:
  - Re-creates one patient + one case (assigned to Dr. Ahmed Khan) via run_agent_form-style fixture.
    Wait — Step 17 hasn't built run_agent_form yet. Use save_case directly with seed data instead.
"""

from __future__ import annotations

import asyncio
import os

import asyncpg
from dotenv import find_dotenv, load_dotenv

from medagent.tools.auth_doctor import auth_doctor
from medagent.tools.find_or_create_patient import find_or_create_patient
from medagent.tools.save_case import save_case
from medagent.tools.update_case_visit import update_case_visit

load_dotenv(find_dotenv())


async def _seed_case() -> tuple[str, str, str]:
    """Insert a fresh patient + case assigned to Dr. Ahmed Khan. Return (patient_id, case_id, doctor_id)."""
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        ahmed_id = str(await conn.fetchval(
            "SELECT id FROM medagent.doctors WHERE name = 'Dr. Ahmed Khan'"
        ))
        sara_id = str(await conn.fetchval(
            "SELECT id FROM medagent.doctors WHERE name = 'Dr. Sara Malik'"
        ))
    finally:
        await conn.close()

    patient = await find_or_create_patient(
        phone="+923009996666", name="TestPatient", cnic="11111-1111111-1", area="F-7"
    )
    case = await save_case(
        patient_id=patient["patient_id"],
        message="chest hurts",
        emergency_type="cardiac",
        urgency="critical",
        agent_advice="Help patient sit upright.",
        doctor_id=ahmed_id,
    )
    return patient["patient_id"], case["case_id"], ahmed_id, sara_id


async def _auth_tests() -> None:
    print("--- auth_doctor ---")
    r = await auth_doctor("ahmed.khan@medagent.test", "demo1234")
    print(f"  [1 valid          ] OK — name={r['name']} specialty={r['specialty']} email={r['email']}")

    for label, kw in [
        ("wrong password",     dict(email="ahmed.khan@medagent.test", password="WRONG")),
        ("unknown email",      dict(email="nobody@example.com",       password="demo1234")),
        ("malformed email",    dict(email="not-an-email",             password="demo1234")),
        ("empty password",     dict(email="ahmed.khan@medagent.test", password="")),
        ("uppercase email",    dict(email="AHMED.KHAN@MEDAGENT.TEST", password="demo1234")),  # should still work (lowercased internally)
    ]:
        try:
            res = await auth_doctor(**kw)
            note = "OK (case-insensitive match)" if label == "uppercase email" else "FAIL — expected ValueError"
            print(f"  [{label:<18}] {note}  {res.get('email','')}")
        except ValueError as e:
            print(f"  [{label:<18}] OK — {e}")
        except Exception as e:
            print(f"  [{label:<18}] FAIL — wrong exception {type(e).__name__}: {e}")


async def _visit_tests(case_id: str, ahmed_id: str, sara_id: str) -> None:
    print("\n--- update_case_visit ---")
    r1 = await update_case_visit(
        case_id=case_id, doctor_id=ahmed_id,
        status_of_visit="in_progress", remarks="Spoke to patient by phone, en route to home visit.",
    )
    print(f"  [1 ahmed updates own case] OK — {r1}")

    r2 = await update_case_visit(
        case_id=case_id, doctor_id=ahmed_id,
        status_of_visit="done",
        remarks="Visit complete. Patient stable. ECG normal. Prescribed nitrate, follow-up in 2 days.",
    )
    print(f"  [2 ahmed transitions to done] OK — {r2}")

    print("\n--- authorisation ---")
    try:
        await update_case_visit(
            case_id=case_id, doctor_id=sara_id,
            status_of_visit="cancelled", remarks="Trying to steal Ahmed's case",
        )
        print("  [3 sara updates ahmed's case] FAIL — should have raised PermissionError")
    except PermissionError as e:
        print(f"  [3 sara updates ahmed's case] OK — {e}")

    print("\n--- validation rejects ---")
    base = dict(case_id=case_id, doctor_id=ahmed_id, status_of_visit="done", remarks="ok")
    for label, ovr in [
        ("bad case_id",     {"case_id": "not-a-uuid"}),
        ("bad doctor_id",   {"doctor_id": "not-a-uuid"}),
        ("bad status",      {"status_of_visit": "completed"}),         # not in enum
        ("status=pending",  {"status_of_visit": "pending"}),           # blocked by enum check
        ("empty remarks",   {"remarks": "  "}),
    ]:
        kw = {**base, **ovr}
        try:
            await update_case_visit(**kw)
            print(f"  [{label:<16}] FAIL — expected ValueError")
        except ValueError as e:
            print(f"  [{label:<16}] OK — {e}")
        except Exception as e:
            print(f"  [{label:<16}] FAIL — wrong exception {type(e).__name__}: {e}")


async def main() -> None:
    print("=== Step 16 tests ===\n")
    _, case_id, ahmed_id, sara_id = await _seed_case()
    print(f"seeded case_id={case_id}\n  ahmed_id={ahmed_id}\n  sara_id={sara_id}\n")
    await _auth_tests()
    await _visit_tests(case_id, ahmed_id, sara_id)


if __name__ == "__main__":
    asyncio.run(main())
