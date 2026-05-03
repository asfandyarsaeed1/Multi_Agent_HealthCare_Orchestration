"""get_doctor — fetch full doctor record by id.

Used by the /api/doctor/cases endpoint to enrich the response (the JWT only
carries id/email/name; the dashboard wants specialty/area/phone too).
"""

from __future__ import annotations

from uuid import UUID

from medagent.db.conn import get_pool


def _to_uuid(label: str, value: str) -> UUID:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be str uuid, got {type(value).__name__}")
    try:
        return UUID(value)
    except (ValueError, TypeError) as e:
        raise ValueError(f"{label} is not a valid uuid: {value!r}") from e


async def get_doctor(doctor_id: str) -> dict | None:
    """Return doctor record or None if not found."""
    did = _to_uuid("doctor_id", doctor_id)
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, email, specialty, city, area, phone, is_available, rating "
            "FROM doctors WHERE id = $1",
            did,
        )
    if row is None:
        return None
    return {
        "doctor_id":    str(row["id"]),
        "name":         row["name"],
        "email":        row["email"],
        "specialty":    row["specialty"],
        "city":         row["city"],
        "area":         row["area"],
        "phone":        row["phone"],
        "is_available": row["is_available"],
        "rating":       float(row["rating"]) if row["rating"] is not None else None,
    }
