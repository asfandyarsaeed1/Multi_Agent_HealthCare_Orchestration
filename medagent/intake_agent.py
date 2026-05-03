"""intake_agent — extract structured patient info from a single-shot message.

Single-turn intake (per v2 plan): the patient is expected to put name + CNIC +
area + issue in one WhatsApp message. The agent pulls structured fields out.
Missing fields come back as None (the issue field is required).

Downstream tools (find_or_create_patient) re-validate format anyway.
"""

from __future__ import annotations

import asyncio
import logging
import sys

from agents import Agent, Runner
from pydantic import BaseModel, Field

from medagent.llm import model

logger = logging.getLogger(__name__)


class PatientIntake(BaseModel):
    """Structured patient intake. `issue` is the only required field."""

    name: str | None = Field(
        default=None, description="Patient's full name if stated. Else null."
    )
    cnic: str | None = Field(
        default=None,
        description=(
            "Pakistani CNIC if stated. Format like 12345-1234567-1 (5-7-1 with hyphens). "
            "Normalize spaces or missing hyphens to canonical form. Else null."
        ),
    )
    area: str | None = Field(
        default=None,
        description=(
            "Islamabad sector code (e.g. F-7, G-9, I-8) or named area "
            "(e.g. Blue Area, DHA-1). Normalize lower-case sector codes to upper-case. "
            "Else null."
        ),
    )
    issue: str = Field(
        description=(
            "Short description of the patient's medical complaint. "
            "Required — extract whatever symptom the patient mentions."
        )
    )


intake_agent = Agent(
    name="Intake Agent",
    instructions=(
        "You are a patient-intake assistant. Extract these fields from the patient's message: "
        "name, cnic, area (Islamabad sector), issue (medical complaint). "
        "If a field is not mentioned, set it to null. "
        "Never invent values. Normalize CNIC to xxxxx-xxxxxxx-x and sector codes to upper-case (F-7 not f7). "
        "Output the structured PatientIntake object."
    ),
    model=model,
    output_type=PatientIntake,
)


async def _main() -> None:
    msg = (
        sys.argv[1] if len(sys.argv) > 1
        else "I'm Ali, CNIC 12345-1234567-1, in F-7, my chest hurts"
    )
    result = await Runner.run(intake_agent, msg)
    print(result.final_output)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    asyncio.run(_main())
