"""triage_agent — classify a patient message into emergency_type + urgency.

Structured output via Pydantic. Never diagnoses — only categorizes.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from enum import Enum

from agents import Agent, Runner
from pydantic import BaseModel, Field

from medagent.llm import model

logger = logging.getLogger(__name__)


class EmergencyType(str, Enum):
    cardiac = "cardiac"
    trauma = "trauma"
    neuro = "neuro"
    general = "general"


class Urgency(str, Enum):
    critical = "critical"
    moderate = "moderate"
    low = "low"


class TriageResult(BaseModel):
    emergency_type: EmergencyType = Field(description="cardiac | trauma | neuro | general")
    urgency: Urgency = Field(description="critical | moderate | low")


triage_agent = Agent(
    name="Triage Agent",
    instructions=(
        "Classify the patient's message into emergency_type and urgency. "
        "emergency_type: 'cardiac' (chest/heart/breathing), 'trauma' (accident/fall/bleeding), "
        "'neuro' (stroke/seizure/loss of consciousness), 'general' (everything else). "
        "urgency: 'critical' (life-threatening), 'moderate' (needs prompt care), 'low' (advice). "
        "NEVER diagnose. Only categorize. Output the structured TriageResult."
    ),
    model=model,
    output_type=TriageResult,
)


async def _main() -> None:
    msg = sys.argv[1] if len(sys.argv) > 1 else "My father has chest pain"
    result = await Runner.run(triage_agent, msg)
    print(result.final_output)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    asyncio.run(_main())
