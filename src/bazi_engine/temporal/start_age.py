"""
Start age calculator — 起运年龄 using the classical 3 days = 1 year rule.
=========================================================================
Pure deterministic logic — no side effects, no external dependencies.
"""

from __future__ import annotations

from datetime import datetime


def calculate_start_age(
    birth_datetime: datetime,
    nearest_jieqi_datetime: datetime,
) -> int:
    """Calculate 起运年龄 using the 3 days = 1 year approximation.

    Traditional rule: every 3 days of difference between birth and the
    nearest 节气 equals 1 year of age when 大运 begins.

    Args:
        birth_datetime: The person's birth date and time.
        nearest_jieqi_datetime: The datetime of the nearest 节气.

    Returns:
        Integer start age, clamped to [1, 12].
    """
    delta = abs((nearest_jieqi_datetime - birth_datetime).days)
    age = round(delta / 3)
    return max(1, min(12, age))
