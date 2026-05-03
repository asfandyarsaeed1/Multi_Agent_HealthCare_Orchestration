"""get_first_aid — fetch DB-stored first-aid instructions for an emergency_type.

Pure SELECT. No LLM. The triage agent picks the bucket; this gives the text.
"""

from __future__ import annotations

import logging

from medagent.db.conn import get_pool

logger = logging.getLogger(__name__)

VALID_EMERGENCY_TYPES = frozenset({"cardiac", "trauma", "neuro", "general"})


def _validate(emergency_type: str) -> None:
    if not isinstance(emergency_type, str):
        raise ValueError(f"emergency_type must be str, got {type(emergency_type).__name__}")
    if emergency_type not in VALID_EMERGENCY_TYPES:
        raise ValueError(
            f"emergency_type must be one of {sorted(VALID_EMERGENCY_TYPES)}, "
            f"got {emergency_type!r}"
        )


async def get_first_aid(emergency_type: str) -> str:
    """Return the instructions text for the given emergency_type.

    Args:
        emergency_type: 'cardiac' | 'trauma' | 'neuro' | 'general'

    Returns:
        Multi-line instructions string straight from the DB.

    Raises:
        ValueError: if emergency_type is not a valid bucket.
        RuntimeError: if no row is seeded for that type (data integrity issue).
    """
    _validate(emergency_type)

    pool = await get_pool()
    async with pool.acquire() as conn:
        text = await conn.fetchval(
            "SELECT instructions FROM first_aid_protocols WHERE emergency_type = $1",
            emergency_type,
        )

    if text is None:
        raise RuntimeError(
            f"first_aid_protocols missing row for emergency_type={emergency_type!r} — re-run seed.sql"
        )
    return text
