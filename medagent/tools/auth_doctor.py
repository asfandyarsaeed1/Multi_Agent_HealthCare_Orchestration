"""auth_doctor — verify a doctor's email + password.

Returns the doctor record on success. Raises ValueError on any failure
(email not found OR wrong password) — same error message either way to
prevent email enumeration.

Backend (Person B) wraps this with whatever session model they choose
(JWT, HTTPBasic, signed cookie). This function is the only password check.
"""

from __future__ import annotations

import logging
import re

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from medagent.db.conn import get_pool

logger = logging.getLogger(__name__)

# Permissive email regex — we don't gatekeep deliverability, just shape.
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_HASHER = PasswordHasher()

# Constant-time dummy verify when email not found. Same shape as a real argon2 hash so
# the verify call takes the same time as a real one. Prevents timing-based enumeration.
_DUMMY_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$"
    "AAAAAAAAAAAAAAAAAAAAAA$"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
)


def _validate(email: str, password: str) -> None:
    if not isinstance(email, str) or not _EMAIL_RE.match(email):
        raise ValueError(f"email must be a valid address, got {email!r}")
    if not isinstance(password, str) or not password:
        raise ValueError("password must be a non-empty string")


async def auth_doctor(email: str, password: str) -> dict:
    """Authenticate a doctor by email + password.

    Returns:
        {doctor_id, name, email, specialty, city, area, phone}
        on success.

    Raises:
        ValueError: if validation fails OR credentials don't match. Same message
                    in both cases (no email enumeration leak).
    """
    _validate(email, password)

    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, name, email, specialty, city, area, phone, password_hash
              FROM doctors
             WHERE email = $1
            """,
            email.lower(),
        )

    # Verify in constant time whether the email exists or not, so attackers
    # can't tell from response timing which emails are registered.
    stored_hash = row["password_hash"] if row and row["password_hash"] else _DUMMY_HASH
    try:
        _HASHER.verify(stored_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        logger.info("auth_doctor: rejected email=%s", email)
        raise ValueError("invalid credentials") from None

    if row is None or row["password_hash"] is None:
        # Should be unreachable (verify above would have raised), but defend anyway.
        raise ValueError("invalid credentials")

    return {
        "doctor_id": str(row["id"]),
        "name":      row["name"],
        "email":     row["email"],
        "specialty": row["specialty"],
        "city":      row["city"],
        "area":      row["area"],
        "phone":     row["phone"],
    }
