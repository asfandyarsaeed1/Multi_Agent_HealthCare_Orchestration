"""find_or_create_patient — upsert a patient row by phone.

Behaviour:
  - First contact for this phone → INSERT new row, is_new=True, is_member=False.
  - Returning patient → keep existing values; only fill columns that are NULL/empty.
    (Hospital staff edits are authoritative — don't overwrite them with intake guesses.)

Plain async function. Wrap with `@function_tool` from medagent.intake_agent
or call directly from runner.py.
"""

from __future__ import annotations

import logging
import re

from medagent.db.conn import get_pool

logger = logging.getLogger(__name__)

# WhatsApp phones for Pakistan: +92 followed by 10 digits. We allow +<10–15> generally.
_PHONE_RE = re.compile(r"^\+\d{10,15}$")
# Pakistani CNIC: 5-7-1 with hyphens. e.g. 12345-1234567-1
_CNIC_RE = re.compile(r"^\d{5}-\d{7}-\d$")


def _validate(
    phone: str,
    name: str | None,
    cnic: str | None,
    area: str | None,
    age: int | None,
) -> None:
    if not isinstance(phone, str) or not _PHONE_RE.match(phone):
        raise ValueError(f"phone must match +<10-15 digits>, got {phone!r}")
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise ValueError("name must be a non-empty string when provided")
    if cnic is not None and (not isinstance(cnic, str) or not _CNIC_RE.match(cnic)):
        raise ValueError(f"cnic must match xxxxx-xxxxxxx-x, got {cnic!r}")
    if area is not None and (not isinstance(area, str) or not area.strip()):
        raise ValueError("area must be a non-empty string when provided")
    if age is not None and (not isinstance(age, int) or not (0 < age <= 120)):
        raise ValueError(f"age must be an int in 1..120, got {age!r}")


async def find_or_create_patient(
    phone: str,
    name: str | None = None,
    cnic: str | None = None,
    area: str | None = None,
    issue: str | None = None,   # accepted for caller convenience; not stored
    age: int | None = None,
) -> dict:
    """Upsert into patients keyed by phone.

    Args:
        phone: WhatsApp phone — primary lookup key.
        name, cnic, area, age: from intake_agent extraction. Optional.
        issue: ignored (kept so callers can splat **intake.model_dump() safely).

    Returns:
        {
          patient_id: str,        # uuid as string
          is_new: bool,           # True if we just inserted, False if existing row
          name, cnic, area, age,
          is_member: bool,
        }
    """
    del issue  # signature-compatibility only

    _validate(phone, name, cnic, area, age)

    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO patients (phone, name, cnic, location, age)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (phone) DO UPDATE SET
                name      = COALESCE(patients.name,     EXCLUDED.name),
                cnic      = COALESCE(patients.cnic,     EXCLUDED.cnic),
                location  = COALESCE(patients.location, EXCLUDED.location),
                age       = COALESCE(patients.age,      EXCLUDED.age),
                updated_at = now()
            RETURNING id, name, cnic, location, age, is_member, (xmax = 0) AS is_new
            """,
            phone, name, cnic, area, age,
        )

    return {
        "patient_id": str(row["id"]),
        "is_new": row["is_new"],
        "name": row["name"],
        "cnic": row["cnic"],
        "area": row["location"],
        "age": row["age"],
        "is_member": row["is_member"],
    }
