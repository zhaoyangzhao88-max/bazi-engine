"""
节气 provider — 精确节气时刻计算
=================================
Compute exact 节 (Jie) solar term datetimes using ``lunarcalendar`` library.

The 12 节 terms mark the beginning of each month in the sexagenary calendar:
  立春→寅月, 惊蛰→卯月, 清明→辰月, 立夏→巳月, 芒种→午月, 小暑→未月,
  立秋→申月, 白露→酉月, 寒露→戌月, 立冬→亥月, 大雪→子月, 小寒→丑月.

API ID mapping for ``lunarcalendar.solarterm.specified_solar_term(year, id)``:
  Even IDs (0, 2, ..., 22) return the 12 节 terms.
  ID 0 = 立春, ID 2 = 惊蛰, ..., ID 22 = 小寒 (of next calendar year).
  Returns UTC timezone-aware datetime.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import lru_cache

from lunarcalendar.solarterm import specified_solar_term

# Beijing timezone (UTC+8)
_BEIJING_TZ = timezone(timedelta(hours=8))

# Mapping: API even-ID → (节 name, month branch index in DIZHI)
# DIZHI = "子丑寅卯辰巳午未申酉戌亥" → indices 0..11
_JIE_INFO: dict[int, tuple[str, int]] = {
    0:  ("立春", 2),   # 寅
    2:  ("惊蛰", 3),   # 卯
    4:  ("清明", 4),   # 辰
    6:  ("立夏", 5),   # 巳
    8:  ("芒种", 6),   # 午
    10: ("小暑", 7),   # 未
    12: ("立秋", 8),   # 申
    14: ("白露", 9),   # 酉
    16: ("寒露", 10),  # 戌
    18: ("立冬", 11),  # 亥
    20: ("大雪", 0),   # 子
    22: ("小寒", 1),   # 丑
}

# 立春 is the year boundary — its API ID is always 0
_LICHUN_ID = 0


@lru_cache(maxsize=256)
def _get_jie_utc(year: int, jie_id: int) -> datetime:
    """Fetch a single 节 datetime in UTC (cached)."""
    return specified_solar_term(year, jie_id)


def _to_beijing(dt: datetime) -> datetime:
    """Convert a timezone-aware datetime to Beijing time."""
    if dt.tzinfo is None:
        # Assume UTC if naive
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_BEIJING_TZ)


def get_jie_dates(year: int) -> list[tuple[datetime, str, int]]:
    """Return all 12 节 dates for a year in Beijing time.

    Args:
        year: Calendar year.

    Returns:
        Sorted list of ``(datetime_beijing, jie_name, month_branch_index)``.
    """
    results: list[tuple[datetime, str, int]] = []
    for jie_id in range(0, 24, 2):
        name, branch_idx = _JIE_INFO[jie_id]
        utc_dt = _get_jie_utc(year, jie_id)
        beijing_dt = _to_beijing(utc_dt)
        results.append((beijing_dt, name, branch_idx))
    return sorted(results, key=lambda x: x[0])


def determine_month_branch(
    birth_datetime: datetime,
    year: int,
) -> tuple[int, int]:
    """Determine the month branch index and effective year for pillar calculation.

    Uses precise 节 boundaries to determine which sexagenary month the birth
    falls in.  Also determines the effective year (which may differ from the
    calendar year if the birth is before 立春).

    Args:
        birth_datetime: Birth date/time as a naive datetime (assumed Beijing time)
            or a timezone-aware datetime.
        year: Calendar year of the birth.

    Returns:
        ``(month_branch_index, effective_year)`` where
        *month_branch_index* is the index into ``DIZHI`` and
        *effective_year* is the year to use for the year pillar
        (may be ``year - 1`` if birth is before 立春).
    """
    # Ensure birth_datetime is timezone-aware in Beijing time
    if birth_datetime.tzinfo is None:
        birth_dt = birth_datetime.replace(tzinfo=_BEIJING_TZ)
    else:
        birth_dt = birth_datetime.astimezone(_BEIJING_TZ)

    # Build a comprehensive sorted list of 节 boundaries spanning the birth.
    # We need 节 dates from the current year and possibly the previous year
    # (for January births that might fall in 子月 or 丑月 of the prior year).
    jie_list: list[tuple[datetime, int]] = []

    # Previous year's 大雪 (ID 20 → 子月) and 小寒 (ID 22 → 丑月, falls in Jan of `year`)
    for jie_id in (20, 22):
        _, branch_idx = _JIE_INFO[jie_id]
        utc_dt = _get_jie_utc(year - 1, jie_id)
        jie_list.append((_to_beijing(utc_dt), branch_idx))

    # Current year's 12 节
    for jie_id in range(0, 24, 2):
        _, branch_idx = _JIE_INFO[jie_id]
        utc_dt = _get_jie_utc(year, jie_id)
        jie_list.append((_to_beijing(utc_dt), branch_idx))

    # Next year's 小寒 (ID 22, falls in Jan of year+1) — for Dec births near year end
    utc_dt = _get_jie_utc(year, 22)
    jie_list.append((_to_beijing(utc_dt), _JIE_INFO[22][1]))

    # Sort by datetime
    jie_list.sort(key=lambda x: x[0])

    # Find the most recent 节 that is <= birth_dt
    # Walk from latest to earliest
    effective_branch = 0  # default: 子月
    effective_year = year

    lichun_dt: datetime | None = None
    # Get 立春 datetime for year boundary check
    lichun_utc = _get_jie_utc(year, _LICHUN_ID)
    lichun_dt = _to_beijing(lichun_utc)

    for i in range(len(jie_list) - 1, -1, -1):
        jie_dt, branch_idx = jie_list[i]
        if birth_dt >= jie_dt:
            effective_branch = branch_idx
            break

    # Determine effective year: if birth is before 立春 of this year, use year-1
    if birth_dt < lichun_dt:
        effective_year = year - 1

    return effective_branch, effective_year
