"""medagent/runner.py — entry points for the backend.

Person C owns this file. Two entry points (same return shape):

    run_agent(message, phone)
        WhatsApp / unstructured-text path. Runs intake_agent (LLM) to extract
        fields from the message, then _run_pipeline.

    run_agent_form(name, cnic, phone, area, issue)
        Web dashboard path. Fields are already structured — bypasses
        intake_agent (saves an LLM call) and goes straight to _run_pipeline.

Both return the v3 11-key dict (5 originals + 6 v2 additions).

Orchestration is plain Python — no orchestrator LLM. LLM calls per request:
  WhatsApp path: intake + triage   (2 calls)
  Web path:      triage only       (1 call)
"""

from __future__ import annotations

import asyncio
import logging
import os
import re

from agents import Runner

from medagent.intake_agent import PatientIntake, intake_agent
from medagent.tools.dispatch import dispatch
from medagent.tools.find_or_create_patient import find_or_create_patient
from medagent.tools.get_first_aid import get_first_aid
from medagent.tools.save_case import save_case
from medagent.triage_agent import triage_agent

logger = logging.getLogger(__name__)

# Hard cap on the triage LLM call. OpenRouter free tier intermittently hangs;
# we'd rather degrade to keyword classification than make the patient wait forever.
TRIAGE_TIMEOUT_S = float(os.getenv("TRIAGE_TIMEOUT_S", "20"))

_KW_CARDIAC = ("chest", "heart", "breath", "breathing", "palpit", "attack", "shortness")
_KW_TRAUMA = ("bleed", "wound", "fracture", "broken", "fall", "fell", "accident", "injur", "cut", "burn")
_KW_NEURO = ("seizure", "stroke", "unconscious", "faint", "paralyz", "slurred", "numb", "convuls")
_KW_CRITICAL = ("severe", "intense", "heavy", "can't", "cannot", "unconscious", "unrespons", "stopped", "no pulse")
_KW_LOW = ("mild", "slight", "minor", "small")


def _triage_fallback(text: str) -> tuple[str, str]:
    """Keyword-based classifier for when the LLM is unavailable. Conservative defaults."""
    t = text.lower()
    if any(k in t for k in _KW_CARDIAC):
        etype = "cardiac"
    elif any(k in t for k in _KW_NEURO):
        etype = "neuro"
    elif any(k in t for k in _KW_TRAUMA):
        etype = "trauma"
    else:
        etype = "general"

    if etype in ("cardiac", "neuro") or any(k in t for k in _KW_CRITICAL):
        urgency = "critical"
    elif any(k in t for k in _KW_LOW):
        urgency = "low"
    else:
        urgency = "moderate"
    return etype, urgency

DISCLAIMER = (
    "⚠️ This guidance is for informational purposes only and does not constitute "
    "medical advice. Please consult a qualified healthcare professional. "
    "In life-threatening emergencies, call emergency services."
)

_PHONE_RE = re.compile(r"^\+\d{10,15}$")
_CNIC_RE = re.compile(r"^\d{5}-\d{7}-\d$")


def _validate_phone(patient_phone: str) -> None:
    if not isinstance(patient_phone, str) or not _PHONE_RE.match(patient_phone):
        raise ValueError(f"patient_phone must match +<10-15 digits>, got {patient_phone!r}")


def _validate_form(
    name: str,
    cnic: str,
    phone: str,
    area: str,
    issue: str,
) -> None:
    _validate_phone(phone)
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be a non-empty string")
    if not isinstance(cnic, str) or not _CNIC_RE.match(cnic):
        raise ValueError(f"cnic must match xxxxx-xxxxxxx-x, got {cnic!r}")
    if not isinstance(area, str) or not area.strip():
        raise ValueError("area must be a non-empty string")
    if not isinstance(issue, str) or not issue.strip():
        raise ValueError("issue must be a non-empty string")


def _format_doctor(doctor: dict) -> str:
    if not doctor:
        return "searching..."
    return f"{doctor['name']} ({doctor['specialty'].title()}, {doctor['area']})"


def _build_response_text(
    patient_name: str | None,
    first_aid: str,
    doctor: dict,
) -> str:
    name_part = f"Dear {patient_name}, " if patient_name else "Dear patient, "
    intro = name_part + "please stay calm. Here is what you can do right now:\n\n"

    if doctor:
        doctor_part = (
            f"\n\nA {doctor['specialty']} doctor has been alerted: "
            f"{doctor['name']} ({doctor['area']}). "
            f"You can also reach them directly at {doctor['phone']}."
        )
    else:
        doctor_part = (
            "\n\nWe are still searching for an available doctor. "
            "Please call your local emergency number if symptoms worsen."
        )

    return f"{intro}{first_aid}{doctor_part}\n\n{DISCLAIMER}"


async def _run_pipeline(intake: PatientIntake, patient_phone: str, raw_message: str) -> dict:
    """Shared orchestration: patient upsert -> triage -> first-aid -> dispatch -> save_case.

    Args:
        intake: structured patient info (from intake_agent or directly from form)
        patient_phone: WhatsApp/contact number — primary key for patients
        raw_message: original message (for activity log; may be a synthesized string in form path)
    """
    # 1. patient profile — upsert keyed by phone
    patient = await find_or_create_patient(
        phone=patient_phone,
        name=intake.name,
        cnic=intake.cnic,
        area=intake.area,
    )
    logger.info("patient: id=%s is_new=%s", patient["patient_id"], patient["is_new"])

    # 2. triage (LLM) — classify emergency_type + urgency.
    # OpenRouter free tier hangs sometimes; cap with TRIAGE_TIMEOUT_S, then keyword fallback.
    try:
        triage_run = await asyncio.wait_for(
            Runner.run(triage_agent, intake.issue), timeout=TRIAGE_TIMEOUT_S,
        )
        triage = triage_run.final_output
        emergency_type = triage.emergency_type.value
        urgency = triage.urgency.value
        logger.info("triage (llm): %s / %s", emergency_type, urgency)
    except (asyncio.TimeoutError, Exception) as exc:
        emergency_type, urgency = _triage_fallback(intake.issue)
        logger.warning(
            "triage LLM failed (%s: %s) — fallback: %s / %s",
            type(exc).__name__, exc, emergency_type, urgency,
        )

    # 3. first aid (DB lookup, NOT LLM)
    first_aid = await get_first_aid(emergency_type)

    # 4. dispatch — find available doctor + send alert
    area_for_lookup = patient["area"] or "Islamabad"
    dispatch_result = await dispatch(
        emergency_type=emergency_type,
        urgency=urgency,
        patient_name=patient["name"] or "Patient",
        patient_phone=patient_phone,
        patient_age=patient["age"],
        patient_area=area_for_lookup,
        patient_is_member=patient["is_member"],
        agent_advice=first_aid,
    )
    doctor = dispatch_result["doctor"]

    # 5. save case (status_of_visit='pending', remarks=NULL — staff/doctor fill later)
    response_text = _build_response_text(patient["name"], first_aid, doctor)
    case = await save_case(
        patient_id=patient["patient_id"],
        message=raw_message,
        emergency_type=emergency_type,
        urgency=urgency,
        agent_advice=first_aid,
        doctor_id=doctor.get("doctor_id") if doctor else None,
    )
    logger.info("case saved: %s", case["case_id"])

    # 6. assemble 11-key response
    return {
        "response": response_text,
        "emergency_type": emergency_type,
        "urgency": urgency,
        "doctor_assigned": _format_doctor(doctor),
        "disclaimer": DISCLAIMER,
        "case_id": case["case_id"],
        "patient_id": patient["patient_id"],
        "is_new_patient": patient["is_new"],
        "doctor_phone": doctor.get("phone", "") if doctor else "",
        "doctor_specialty": doctor.get("specialty", "") if doctor else "",
        "first_aid": first_aid,
    }


async def run_agent(message: str, patient_phone: str) -> dict:
    """WhatsApp / unstructured-text entry. Runs intake_agent then _run_pipeline."""
    if not isinstance(message, str) or not message.strip():
        raise ValueError("message must be a non-empty string")
    _validate_phone(patient_phone)

    logger.info("run_agent: phone=%s message=%r", patient_phone, message[:80])

    intake_run = await Runner.run(intake_agent, message)
    intake = intake_run.final_output
    logger.info("intake: name=%s area=%s issue=%r", intake.name, intake.area, intake.issue[:60])

    return await _run_pipeline(intake, patient_phone, raw_message=message)


async def run_agent_form(
    name: str,
    cnic: str,
    phone: str,
    area: str,
    issue: str,
) -> dict:
    """Web dashboard entry. Fields are pre-structured — skips intake_agent."""
    _validate_form(name=name, cnic=cnic, phone=phone, area=area, issue=issue)
    logger.info(
        "run_agent_form: phone=%s name=%s area=%s issue=%r",
        phone, name, area, issue[:60],
    )

    intake = PatientIntake(name=name, cnic=cnic, area=area, issue=issue)
    # Store just the issue in cases.message — name/cnic/area live on the patient row already.
    # (The doctor reading the case sees clean text, not the synthesized form prefix.)
    return await _run_pipeline(intake, phone, raw_message=issue)
