"""save_case — INSERT one row into cases.

`status_of_visit` defaults to 'pending' and `remarks` to NULL — hospital staff
fills both later.
"""

from __future__ import annotations

import logging
from uuid import UUID

from medagent.db.conn import get_pool

logger = logging.getLogger(__name__)

VALID_EMERGENCY_TYPES = frozenset({"cardiac", "trauma", "neuro", "general"})
VALID_URGENCY = frozenset({"critical", "moderate", "low"})


def _to_uuid(label: str, value: str | None, *, required: bool) -> UUID | None:
    if value is None:
        if required:
            raise ValueError(f"{label} is required")
        return None
    try:
        return UUID(value)
    except (ValueError, TypeError, AttributeError) as e:
        raise ValueError(f"{label} is not a valid uuid: {value!r}") from e


def _validate(
    patient_id: str,
    message: str,
    emergency_type: str,
    urgency: str,
    agent_advice: str,
    doctor_id: str | None,
) -> tuple[UUID, UUID | None]:
    pid = _to_uuid("patient_id", patient_id, required=True)
    did = _to_uuid("doctor_id", doctor_id, required=False)
    if not isinstance(message, str) or not message.strip():
        raise ValueError("message must be a non-empty string")
    if not isinstance(agent_advice, str) or not agent_advice.strip():
        raise ValueError("agent_advice must be a non-empty string")
    if emergency_type not in VALID_EMERGENCY_TYPES:
        raise ValueError(
            f"emergency_type must be one of {sorted(VALID_EMERGENCY_TYPES)}, "
            f"got {emergency_type!r}"
        )
    if urgency not in VALID_URGENCY:
        raise ValueError(
            f"urgency must be one of {sorted(VALID_URGENCY)}, got {urgency!r}"
        )
    return pid, did


async def save_case(
    patient_id: str,
    message: str,
    emergency_type: str,
    urgency: str,
    agent_advice: str,
    doctor_id: str | None = None,
) -> dict:
    """Insert a row into cases.

    Returns:
        {saved: True, case_id: <uuid str>} on success
        Raises ValueError on validation failure (no DB write)
    """
    pid, did = _validate(patient_id, message, emergency_type, urgency, agent_advice, doctor_id)

    pool = await get_pool()
    async with pool.acquire() as conn:
        case_id = await conn.fetchval(
            """
            INSERT INTO cases
                (patient_id, message, emergency_type, urgency, agent_advice, doctor_id)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING id
            """,
            pid, message, emergency_type, urgency, agent_advice, did,
        )

    return {"saved": True, "case_id": str(case_id)}
