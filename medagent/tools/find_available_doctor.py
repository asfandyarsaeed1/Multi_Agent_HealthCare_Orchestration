"""find_available_doctor — pick the best matching doctor for a (specialty, area).

Match priority (location-first, per spec):
  1. exact: specialty + area + schedule covers now
  2. fallback A: specialty + any area (city-wide) + schedule covers now
  3. fallback B: specialty + any area + ignore schedule, but PREFER same area first
     (so a patient in F-8 still gets the F-8 doctor when they're off-schedule).

Returns empty dict only if no doctor for that specialty exists at all.

Pakistan local time is used for "now". Postgres day_of_week is 0=Sun..6=Sat.
"""

from __future__ import annotations

import logging
from datetime import datetime, time, timedelta, timezone

from medagent.db.conn import get_pool

logger = logging.getLogger(__name__)

VALID_SPECIALTIES = frozenset({"cardiology", "trauma", "neuro", "general"})
# Pakistan Standard Time is UTC+5 year-round (no DST), so a fixed offset is correct
# and avoids the Windows tzdata dependency.
PAK_TZ = timezone(timedelta(hours=5), name="Asia/Karachi")


def _validate(specialty: str, area: str) -> None:
    if not isinstance(specialty, str) or specialty not in VALID_SPECIALTIES:
        raise ValueError(
            f"specialty must be one of {sorted(VALID_SPECIALTIES)}, got {specialty!r}"
        )
    if not isinstance(area, str) or not area.strip():
        raise ValueError(f"area must be a non-empty string, got {area!r}")


def _now_pak() -> tuple[int, time]:
    """Return (day_of_week 0=Sun..6=Sat, time-of-day) in Pakistan timezone."""
    n = datetime.now(PAK_TZ)
    pg_dow = (n.weekday() + 1) % 7  # Python: Mon=0..Sun=6 → Postgres: Sun=0..Sat=6
    return pg_dow, n.time()


_SELECT_FIELDS = (
    "d.id, d.name, d.specialty, d.city, d.area, "
    "d.phone, d.whatsapp_id, d.discord_user_id, d.rating"
)


async def find_available_doctor(specialty: str, area: str) -> dict:
    """See module docstring for match priority."""
    _validate(specialty, area)
    dow, now_t = _now_pak()
    logger.debug("looking up specialty=%s area=%s dow=%s now=%s", specialty, area, dow, now_t)

    pool = await get_pool()
    async with pool.acquire() as conn:
        # 1. exact match
        row = await conn.fetchrow(
            f"""
            SELECT {_SELECT_FIELDS}
              FROM doctors d
              JOIN doctor_schedules s ON s.doctor_id = d.id
             WHERE d.is_available
               AND d.specialty = $1
               AND d.area = $2
               AND s.day_of_week = $3
               AND s.start_time <= $4::time
               AND s.end_time   >= $4::time
             ORDER BY d.rating DESC
             LIMIT 1
            """,
            specialty, area, dow, now_t,
        )
        matched_area = row is not None
        matched_schedule = row is not None

        # 2. specialty + any area (still in-schedule)
        if row is None:
            row = await conn.fetchrow(
                f"""
                SELECT {_SELECT_FIELDS}
                  FROM doctors d
                  JOIN doctor_schedules s ON s.doctor_id = d.id
                 WHERE d.is_available
                   AND d.specialty = $1
                   AND s.day_of_week = $2
                   AND s.start_time <= $3::time
                   AND s.end_time   >= $3::time
                 ORDER BY d.rating DESC
                 LIMIT 1
                """,
                specialty, dow, now_t,
            )
            matched_schedule = row is not None

        # 3. specialty only — ignore schedule, but prefer same-area first.
        # ORDER BY puts area matches at the top; rating breaks ties.
        if row is None:
            row = await conn.fetchrow(
                f"""
                SELECT {_SELECT_FIELDS}
                  FROM doctors d
                 WHERE d.is_available AND d.specialty = $1
                 ORDER BY (d.area = $2) DESC, d.rating DESC
                 LIMIT 1
                """,
                specialty, area,
            )
            if row is not None and row["area"] == area:
                matched_area = True

    if row is None:
        logger.warning("no doctor found for specialty=%s", specialty)
        return {}

    return {
        "doctor_id": str(row["id"]),
        "name": row["name"],
        "specialty": row["specialty"],
        "city": row["city"],
        "area": row["area"],
        "phone": row["phone"],
        "whatsapp_id": row["whatsapp_id"],
        "discord_user_id": row["discord_user_id"],
        "rating": float(row["rating"]),
        "matched_area": matched_area,
        "matched_schedule": matched_schedule,
    }
