"""
节气 provider — real implementation delegating to calculator.jieqi.
====================================================================
Uses ``lunarcalendar`` for exact 节 datetimes via the calculator module.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

# Beijing timezone (UTC+8)
_BEIJING_TZ = timezone(timedelta(hours=8))


def get_nearest_jieqi(birth_datetime: datetime) -> datetime:
    """Return the datetime of the nearest 节 at or before birth_datetime.

    Uses the precise solar term data from ``calculator.jieqi``.

    Args:
        birth_datetime: The person's birth date and time.  If naive, assumed
            to be Beijing time (UTC+8).

    Returns:
        The datetime of the most recent 节 on or before *birth_datetime*,
        as a naive datetime in Beijing time.
    """
    from bazi_engine.calculator.jieqi import get_jie_dates

    # Ensure birth is timezone-aware in Beijing time
    if birth_datetime.tzinfo is None:
        birth_dt = birth_datetime.replace(tzinfo=_BEIJING_TZ)
    else:
        birth_dt = birth_datetime.astimezone(_BEIJING_TZ)

    year = birth_dt.year

    # Collect all 节 dates from (year-1) and year to find the one at or before birth
    all_jie: list[datetime] = []
    for y in (year - 1, year):
        for jie_dt, _name, _branch in get_jie_dates(y):
            all_jie.append(jie_dt)

    all_jie.sort()

    # Walk backwards to find the most recent 节 <= birth_dt
    for jie_dt in reversed(all_jie):
        if birth_dt >= jie_dt:
            # Return as naive datetime (Beijing time) for downstream use
            return jie_dt.replace(tzinfo=None)

    # Fallback: birth is before all known 节 — return the earliest one
    return all_jie[0].replace(tzinfo=None)
