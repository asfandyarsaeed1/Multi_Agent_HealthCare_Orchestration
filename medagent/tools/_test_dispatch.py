"""Step 10 (v3) multi-case test for dispatch composite — uses new send_alert signature."""

from __future__ import annotations

import asyncio
import logging

from medagent.tools.dispatch import dispatch


def _short(r: dict) -> str:
    d = r.get("doctor") or {}
    a = r.get("alert") or {}
    if not d:
        return f"NO DOCTOR  alert={a}"
    return (
        f"doctor={d['name']} ({d['specialty']}, {d['area']})  "
        f"alert.sent={a.get('sent')}  channel={a.get('channel')}"
    )


BASE = dict(
    urgency="critical",
    patient_name="Ali", patient_phone="+923009998877",
    patient_age=58, patient_is_member=True,
    agent_advice="Help patient sit upright. Loosen clothing.",
)


async def _happy() -> None:
    print("--- happy paths (stub mode while telegram_chat_ids are all NULL) ---")
    r1 = await dispatch(emergency_type="cardiac", patient_area="F-7", **BASE)
    print(f"  [1 cardiac F-7  ] {_short(r1)}")
    r2 = await dispatch(emergency_type="trauma", patient_area="I-8", **BASE)
    print(f"  [2 trauma I-8   ] {_short(r2)}")
    r3 = await dispatch(emergency_type="general", patient_area="F-7", **BASE)
    print(f"  [3 general F-7  ] {_short(r3)}  (general doctor in E-7 — fallback)")


async def _validation() -> None:
    print("\n--- validation rejects ---")
    overrides = [
        ("bad emergency_type", {"emergency_type": "ortho", "patient_area": "F-7"}),
        ("bad urgency",        {"emergency_type": "cardiac", "patient_area": "F-7", "urgency": "urgent"}),
        ("empty patient_name", {"emergency_type": "cardiac", "patient_area": "F-7", "patient_name": "  "}),
        ("empty area",         {"emergency_type": "cardiac", "patient_area": ""}),
        ("non-bool member",    {"emergency_type": "cardiac", "patient_area": "F-7", "patient_is_member": "yes"}),
    ]
    for label, ovr in overrides:
        kw = {**BASE, **ovr}
        try:
            await dispatch(**kw)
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
