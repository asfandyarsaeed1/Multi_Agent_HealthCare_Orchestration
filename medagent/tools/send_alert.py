"""send_alert — deliver a doctor alert via Discord DM.

Discord (not Telegram, which is blocked in Pakistan without VPN).

Two-step Discord DM flow:
  POST /users/@me/channels   {recipient_id: <user_id>}  -> {id: <dm_channel_id>}
  POST /channels/<dm_channel_id>/messages  {content: <text>}

Stub mode kicks in when either:
  - DISCORD_BOT_TOKEN env is missing, OR
  - the doctor's discord_user_id is None (doctor hasn't joined the server / been registered yet)

Stub mode logs the formatted message and returns sent=True so the agent flow keeps moving.
"""

from __future__ import annotations

import logging
import os
import re

import httpx

logger = logging.getLogger(__name__)

VALID_EMERGENCY_TYPES = frozenset({"cardiac", "trauma", "neuro", "general"})
VALID_URGENCY = frozenset({"critical", "moderate", "low"})
_PHONE_RE = re.compile(r"^\+\d{10,15}$")
_DISCORD_API = "https://discord.com/api/v10"


def _validate(
    doctor_discord_user_id: str | None,
    doctor_name: str,
    doctor_specialty: str,
    doctor_area: str,
    patient_name: str,
    patient_phone: str,
    patient_age: int | None,
    patient_location: str,
    patient_is_member: bool,
    emergency_type: str,
    urgency: str,
    agent_advice: str,
) -> None:
    if doctor_discord_user_id is not None and not isinstance(doctor_discord_user_id, str):
        raise ValueError(
            f"doctor_discord_user_id must be str or None, got {type(doctor_discord_user_id).__name__}"
        )
    if not isinstance(doctor_name, str) or not doctor_name.strip():
        raise ValueError("doctor_name must be a non-empty string")
    if not isinstance(doctor_specialty, str) or not doctor_specialty.strip():
        raise ValueError("doctor_specialty must be a non-empty string")
    if not isinstance(doctor_area, str) or not doctor_area.strip():
        raise ValueError("doctor_area must be a non-empty string")
    if not isinstance(patient_name, str) or not patient_name.strip():
        raise ValueError("patient_name must be a non-empty string")
    if not isinstance(patient_phone, str) or not _PHONE_RE.match(patient_phone):
        raise ValueError(f"patient_phone must match +<10-15 digits>, got {patient_phone!r}")
    if patient_age is not None and (not isinstance(patient_age, int) or not (0 < patient_age <= 120)):
        raise ValueError(f"patient_age must be int in 1..120 or None, got {patient_age!r}")
    if not isinstance(patient_location, str) or not patient_location.strip():
        raise ValueError("patient_location must be a non-empty string")
    if not isinstance(patient_is_member, bool):
        raise ValueError(f"patient_is_member must be bool, got {type(patient_is_member).__name__}")
    if emergency_type not in VALID_EMERGENCY_TYPES:
        raise ValueError(
            f"emergency_type must be one of {sorted(VALID_EMERGENCY_TYPES)}, got {emergency_type!r}"
        )
    if urgency not in VALID_URGENCY:
        raise ValueError(f"urgency must be one of {sorted(VALID_URGENCY)}, got {urgency!r}")
    if not isinstance(agent_advice, str) or not agent_advice.strip():
        raise ValueError("agent_advice must be a non-empty string")


def _format_message(
    doctor_name: str,
    doctor_specialty: str,
    doctor_area: str,
    patient_name: str,
    patient_phone: str,
    patient_age: int | None,
    patient_location: str,
    patient_is_member: bool,
    emergency_type: str,
    urgency: str,
    agent_advice: str,
) -> str:
    age_str = f"age {patient_age}" if patient_age is not None else "age unknown"
    member_str = "MEMBER" if patient_is_member else "NEW PATIENT"
    location_match = "(same area)" if doctor_area == patient_location else "(nearest available)"
    return (
        f"🚨 **MedAgent Alert** -> **{doctor_name}** ({doctor_specialty}, {doctor_area}) {location_match}\n\n"
        f"**[{urgency.upper()} {emergency_type.upper()}]**\n"
        f"**Patient:** {patient_name} ({age_str}, {member_str})\n"
        f"**Location:** {patient_location}\n"
        f"**Phone:** {patient_phone}\n\n"
        f"**Advice given to patient:**\n{agent_advice}"
    )


async def _send_discord_dm(user_id: str, text: str, token: str) -> dict:
    headers = {"Authorization": f"Bot {token}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. open (or get) DM channel with this user
        ch_resp = await client.post(
            f"{_DISCORD_API}/users/@me/channels",
            json={"recipient_id": user_id},
            headers=headers,
        )
        if ch_resp.status_code != 200:
            logger.warning("Discord open DM failed: %s %s", ch_resp.status_code, ch_resp.text[:200])
            return {
                "sent": False, "channel": "discord",
                "error": f"open_dm {ch_resp.status_code}: {ch_resp.text[:200]}",
            }
        dm_channel_id = ch_resp.json()["id"]

        # 2. send the message
        msg_resp = await client.post(
            f"{_DISCORD_API}/channels/{dm_channel_id}/messages",
            json={"content": text},
            headers=headers,
        )
    if msg_resp.status_code != 200:
        logger.warning("Discord sendMessage failed: %s %s", msg_resp.status_code, msg_resp.text[:200])
        return {
            "sent": False, "channel": "discord",
            "error": f"send_msg {msg_resp.status_code}: {msg_resp.text[:200]}",
        }
    return {
        "sent": True, "channel": "discord",
        "dm_channel_id": dm_channel_id,
        "discord_message_id": msg_resp.json()["id"],
    }


async def send_alert(
    doctor_discord_user_id: str | None,
    doctor_name: str,
    doctor_specialty: str,
    doctor_area: str,
    patient_name: str,
    patient_phone: str,
    patient_age: int | None,
    patient_location: str,
    patient_is_member: bool,
    emergency_type: str,
    urgency: str,
    agent_advice: str,
) -> dict:
    """Send a doctor alert via Discord DM. Stub fallback if token/user_id missing.

    Doctor identity is included in the message so a single DM channel can carry
    alerts for multiple doctors (the demo wires every doctor to one Discord ID).
    """
    _validate(
        doctor_discord_user_id, doctor_name, doctor_specialty, doctor_area,
        patient_name, patient_phone, patient_age,
        patient_location, patient_is_member, emergency_type, urgency, agent_advice,
    )

    message = _format_message(
        doctor_name, doctor_specialty, doctor_area,
        patient_name, patient_phone, patient_age, patient_location,
        patient_is_member, emergency_type, urgency, agent_advice,
    )

    token = os.getenv("DISCORD_BOT_TOKEN")

    if not token or not doctor_discord_user_id:
        reason = "DISCORD_BOT_TOKEN missing" if not token else "doctor.discord_user_id is NULL"
        logger.info("[STUB send_alert] (%s) -> user_id=%s\n%s", reason, doctor_discord_user_id, message)
        return {"sent": True, "channel": "stub", "reason": reason, "preview": message}

    return await _send_discord_dm(doctor_discord_user_id, message, token)
