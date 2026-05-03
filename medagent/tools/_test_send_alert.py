"""Step 15b multi-case test for send_alert (Discord + stub fallback)."""

from __future__ import annotations

import asyncio
import logging
import os

from dotenv import find_dotenv, load_dotenv

from medagent.tools.send_alert import send_alert

load_dotenv(find_dotenv())

BASE_PATIENT = dict(
    patient_name="Asfandyar",
    patient_phone="+923129677783",
    patient_age=58,
    patient_location="F-7",
    patient_is_member=True,
    emergency_type="cardiac",
    urgency="critical",
    agent_advice="Help patient sit upright. Loosen clothing. Do NOT give food or water.",
)


async def _happy() -> None:
    print("--- happy paths (stub mode unless DISCORD_BOT_TOKEN set + user_id provided) ---")
    token = os.getenv("DISCORD_BOT_TOKEN")
    print(f"  DISCORD_BOT_TOKEN present: {bool(token)}\n")

    r1 = await send_alert(doctor_discord_user_id=None, **BASE_PATIENT)
    print(f"  [1 user_id=None]  channel={r1['channel']}  reason={r1.get('reason','-')}")

    r2 = await send_alert(doctor_discord_user_id="000000000000000000", **BASE_PATIENT)
    print(f"  [2 user_id=fake] channel={r2['channel']}  detail={r2.get('error') or r2.get('reason') or r2.get('discord_message_id')}")


async def _validation() -> None:
    print("\n--- validation rejects ---")
    overrides = [
        ("bad patient_phone",  {"patient_phone": "923129677783"}),
        ("empty patient_name", {"patient_name": "  "}),
        ("bad age",            {"patient_age": 999}),
        ("empty location",     {"patient_location": ""}),
        ("non-bool member",    {"patient_is_member": "yes"}),
        ("bad emergency_type", {"emergency_type": "ortho"}),
        ("bad urgency",        {"urgency": "urgent"}),
        ("empty advice",       {"agent_advice": ""}),
    ]
    for label, ovr in overrides:
        kw = {**BASE_PATIENT, "doctor_discord_user_id": None, **ovr}
        try:
            await send_alert(**kw)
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
