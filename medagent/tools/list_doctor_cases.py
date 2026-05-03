"""list_doctor_cases — return all cases assigned to a doctor, with patient info.

Used by the doctor portal (`GET /api/doctor/cases`). Ordering:
  pending      → first   (most urgent: needs the doctor's attention)
  in_progress  → next
  done/cancelled → last (still visible for history; doctor can edit remarks)
Within each bucket: most recent first.
"""

from __future__ import annotations

import logging
from uuid import UUID

from medagent.db.conn import get_pool

logger = logging.getLogger(__name__)


def _to_uuid(label: str, value: str) -> UUID:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be str uuid, got {type(value).__name__}")
    try:
        return UUID(value)
    except (ValueError, TypeError) as e:
        raise ValueError(f"{label} is not a valid uuid: {value!r}") from e


async def list_doctor_cases(doctor_id: str) -> list[dict]:
    """Return list of cases for a doctor.

    Args:
        doctor_id: uuid string of the doctor.

    Returns:
        list of dicts. Empty list if no cases. Each dict:
        {
          case_id, message, emergency_type, urgency, agent_advice,
          status_of_visit, remarks, created_at, updated_at,
          patient_id, patient_name, patient_phone, patient_area,
          patient_age, patient_is_member, patient_cnic,
        }

    Raises:
        ValueError: if doctor_id is not a valid uuid.
    """
    did = _to_uuid("doctor_id", doctor_id)

    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                c.id              AS case_id,
                c.message,
                c.emergency_type,
                c.urgency,
                c.agent_advice,
                c.status_of_visit,
                c.remarks,
                c.created_at,
                c.updated_at,
                p.id              AS patient_id,
                p.name            AS patient_name,
                p.phone           AS patient_phone,
                p.location        AS patient_area,
                p.age             AS patient_age,
                p.is_member       AS patient_is_member,
                p.cnic            AS patient_cnic
              FROM cases c
              JOIN patients p ON p.id = c.patient_id
             WHERE c.doctor_id = $1
             ORDER BY
                (c.status_of_visit = 'pending')      DESC,
                (c.status_of_visit = 'in_progress')  DESC,
                c.created_at DESC
            """,
            did,
        )

    return [
        {
            "case_id":           str(r["case_id"]),
            "message":           r["message"],
            "emergency_type":    r["emergency_type"],
            "urgency":           r["urgency"],
            "agent_advice":      r["agent_advice"],
            "status_of_visit":   r["status_of_visit"],
            "remarks":           r["remarks"],
            "created_at":        r["created_at"].isoformat(),
            "updated_at":        r["updated_at"].isoformat(),
            "patient_id":        str(r["patient_id"]),
            "patient_name":      r["patient_name"],
            "patient_phone":     r["patient_phone"],
            "patient_area":      r["patient_area"],
            "patient_age":       r["patient_age"],
            "patient_is_member": r["patient_is_member"],
            "patient_cnic":      r["patient_cnic"],
        }
        for r in rows
    ]
