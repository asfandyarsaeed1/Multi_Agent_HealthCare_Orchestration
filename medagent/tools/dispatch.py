"""dispatch — find a doctor and alert them. Pure Python composite of two tools.

Why not an LLM agent: the cardiac→cardiology mapping is a 4-key dict, doctor
selection is SQL, and the alert is a function call. Wrapping this in an LLM
costs tokens and adds non-determinism for zero benefit.

Called from runner.py (Step 11) once triage produces emergency_type + urgency.
"""

from __future__ import annotations

import logging

from medagent.tools.find_available_doctor import find_available_doctor
from medagent.tools.send_alert import send_alert

logger = logging.getLogger(__name__)

# triage_agent emits emergency_type ∈ {cardiac, trauma, neuro, general}
# doctors table has specialty ∈ {cardiology, trauma, neuro, general}
SPECIALTY_MAP: dict[str, str] = {
    "cardiac": "cardiology",
    "trauma":  "trauma",
    "neuro":   "neuro",
    "general": "general",
}


async def dispatch(
    emergency_type: str,
    urgency: str,
    patient_name: str,
    patient_phone: str,
    patient_age: int | None,
    patient_area: str,
    patient_is_member: bool,
    agent_advice: str,
) -> dict:
    """Find an available doctor for the case and send the alert.

    Returns:
        {
          "doctor":  <find_available_doctor dict, or {} if none>,
          "alert":   <send_alert dict, or {sent: False, reason: ...}>,
        }

    Raises:
        ValueError: if emergency_type is not in SPECIALTY_MAP (downstream tools
                    re-validate everything else).
    """
    if emergency_type not in SPECIALTY_MAP:
        raise ValueError(
            f"emergency_type must be one of {sorted(SPECIALTY_MAP)}, got {emergency_type!r}"
        )
    specialty = SPECIALTY_MAP[emergency_type]

    doctor = await find_available_doctor(specialty, patient_area)
    if not doctor:
        logger.warning("dispatch: no doctor for specialty=%s area=%s", specialty, patient_area)
        return {
            "doctor": {},
            "alert":  {"sent": False, "reason": f"no doctor for specialty={specialty}"},
        }

    alert = await send_alert(
        doctor_discord_user_id = doctor.get("discord_user_id"),
        doctor_name             = doctor["name"],
        doctor_specialty        = doctor["specialty"],
        doctor_area             = doctor["area"],
        patient_name            = patient_name,
        patient_phone           = patient_phone,
        patient_age             = patient_age,
        patient_location        = patient_area,
        patient_is_member       = patient_is_member,
        emergency_type          = emergency_type,
        urgency                 = urgency,
        agent_advice            = agent_advice,
    )
    return {"doctor": doctor, "alert": alert}
