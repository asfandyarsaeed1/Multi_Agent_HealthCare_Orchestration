"""Step 8 multi-case test for intake_agent.

Runs 4 patient messages of varying completeness against the LLM and prints
which fields it extracted. Costs ~4 free OpenRouter calls.
"""

from __future__ import annotations

import asyncio

from agents import Runner

from medagent.intake_agent import PatientIntake, intake_agent


CASES = [
    ("full",
     "I'm Ali, CNIC 12345-1234567-1, in F-7, my chest hurts",
     {"name": "Ali", "cnic": "12345-1234567-1", "area": "F-7"}),
    ("no cnic",
     "I'm Sara from G-9 sector, having severe headache and dizziness",
     {"name": "Sara", "area": "G-9", "cnic_None": True}),
    ("just symptom",
     "I have chest pain",
     {"issue_present": True}),
    ("lowercase area",
     "Bilal here, i-8, fell down stairs, arm is bleeding",
     {"name": "Bilal", "area_upper": True}),
]


def _check(label: str, expect: dict, got: PatientIntake) -> str:
    """Soft check — flag unexpected, but don't error."""
    notes = []
    if "name" in expect and got.name != expect["name"]:
        notes.append(f"name expected {expect['name']!r} got {got.name!r}")
    if "cnic" in expect and got.cnic != expect["cnic"]:
        notes.append(f"cnic expected {expect['cnic']!r} got {got.cnic!r}")
    if expect.get("cnic_None") and got.cnic is not None:
        notes.append(f"cnic expected None got {got.cnic!r}")
    if "area" in expect and got.area != expect["area"]:
        notes.append(f"area expected {expect['area']!r} got {got.area!r}")
    if expect.get("area_upper") and (got.area is None or got.area != got.area.upper()):
        notes.append(f"area expected upper-case got {got.area!r}")
    if expect.get("issue_present") and not got.issue.strip():
        notes.append("issue empty")
    return "OK" if not notes else "PARTIAL: " + "; ".join(notes)


async def main() -> None:
    print(f"--- intake_agent test ({len(CASES)} cases, free OpenRouter) ---")
    for label, msg, expect in CASES:
        result = await Runner.run(intake_agent, msg)
        out: PatientIntake = result.final_output
        verdict = _check(label, expect, out)
        print(f"\n[{label}] msg: {msg}")
        print(f"   got: name={out.name!r}  cnic={out.cnic!r}  area={out.area!r}  issue={out.issue!r}")
        print(f"   {verdict}")


if __name__ == "__main__":
    asyncio.run(main())
