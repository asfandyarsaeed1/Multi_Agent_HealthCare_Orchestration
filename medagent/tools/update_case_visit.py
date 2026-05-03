"""update_case_visit — doctor records visit status + remarks for a case.

Authorisation is at SQL level: the UPDATE filters by both case_id AND
doctor_id, so a doctor can only update cases assigned to them. If 0 rows
match, we raise PermissionError.
"""

from __future__ import annotations

import logging
from uuid import UUID

from medagent.db.conn import get_pool

logger = logging.getLogger(__name__)

VALID_STATUS = frozenset({"in_progress", "done", "cancelled"})  # 'pending' is set by save_case only


def _to_uuid(label: str, value: str) -> UUID:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be str uuid, got {type(value).__name__}")
    try:
        return UUID(value)
    except (ValueError, TypeError) as e:
        raise ValueError(f"{label} is not a valid uuid: {value!r}") from e


def _validate(
    case_id: str,
    doctor_id: str,
    status_of_visit: str,
    remarks: str,
) -> tuple[UUID, UUID]:
    cid = _to_uuid("case_id", case_id)
    did = _to_uuid("doctor_id", doctor_id)
    if status_of_visit not in VALID_STATUS:
        raise ValueError(
            f"status_of_visit must be one of {sorted(VALID_STATUS)}, got {status_of_visit!r}"
        )
    if not isinstance(remarks, str) or not remarks.strip():
        raise ValueError("remarks must be a non-empty string (doctor's notes are required)")
    return cid, did


async def update_case_visit(
    case_id: str,
    doctor_id: str,
    status_of_visit: str,
    remarks: str,
) -> dict:
    """Doctor updates one of their own cases.

    Returns:
        {updated: True, case_id, status_of_visit}

    Raises:
        ValueError: validation failure.
        PermissionError: case doesn't exist OR isn't assigned to this doctor.
    """
    cid, did = _validate(case_id, doctor_id, status_of_visit, remarks)

    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            UPDATE cases
               SET status_of_visit = $3,
                   remarks         = $4,
                   updated_at      = now()
             WHERE id = $1 AND doctor_id = $2
            RETURNING id
            """,
            cid, did, status_of_visit, remarks,
        )

    if row is None:
        logger.warning("update_case_visit: no case %s for doctor %s", cid, did)
        raise PermissionError(
            f"case {case_id} is not assigned to doctor {doctor_id} (or does not exist)"
        )

    return {"updated": True, "case_id": str(row["id"]), "status_of_visit": status_of_visit}
