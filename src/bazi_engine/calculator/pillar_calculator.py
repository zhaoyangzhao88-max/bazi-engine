"""
天文历法柱计算器 — PillarCalculator
=====================================
Compute four pillars (年柱/月柱/日柱/时柱) from solar birth date/time.

Internalized from bazi-master-analysis BaziCalculator.
Uses ``lunarcalendar`` for solar→lunar conversion.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from bazi_engine.constants import (
    TIANGAN,
    DIZHI,
    STEM_ELEMENT,
    BRANCH_ELEMENT,
    WUXING_SHENG,
    WUXING_KE,
    STEM_YIN_YANG,
)

# ── Time-period mapping (时辰 → 地支) ────────────────────────

_HOUR_TO_BRANCH: list[tuple[tuple[int, int], str]] = [
    ((23, 1), "子"),
    ((1, 3), "丑"),
    ((3, 5), "寅"),
    ((5, 7), "卯"),
    ((7, 9), "辰"),
    ((9, 11), "巳"),
    ((11, 13), "午"),
    ((13, 15), "未"),
    ((15, 17), "申"),
    ((17, 19), "酉"),
    ((19, 21), "戌"),
    ((21, 23), "亥"),
]

# 五虎遁年上起月法: year_stem → stem index for 寅月 (month starting at 立春)
# Formula: month_stem_index = (offset + month_offset_from_yin) % 10
# where month_offset_from_yin = (branch_index - 2) % 12
_YEAR_GAN_MONTH_OFFSET: dict[str, int] = {
    "甲": 2, "己": 2,  # 甲己之年丙作首 → 丙=2 (寅月 stem)
    "乙": 4, "庚": 4,  # 乙庚之岁戊为头 → 戊=4
    "丙": 6, "辛": 6,  # 丙辛之岁寻庚上 → 庚=6
    "丁": 8, "壬": 8,  # 丁壬壬寅顺水流 → 壬=8
    "戊": 0, "癸": 0,  # 戊癸之年甲好求 → 甲=0
}

# 五鼠遁日上起时法: day_stem → base gan index for 子时
_DAY_GAN_HOUR_OFFSET: dict[str, int] = {
    "甲": 0, "己": 0,  # 甲己还加甲
    "乙": 2, "庚": 2,  # 乙庚丙作初
    "丙": 4, "辛": 4,  # 丙辛从戊起
    "丁": 6, "壬": 6,  # 丁壬庚子居
    "戊": 8, "癸": 8,  # 戊癸何方发, 壬子是真途
}


@dataclass
class PillarResult:
    """Computed pillar with stem, branch, and five-element tuple."""

    gan: str
    zhi: str
    wuxing: tuple[str, str]


@dataclass
class ComputedPillars:
    """All four computed pillars."""

    year: PillarResult
    month: PillarResult
    day: PillarResult
    hour: PillarResult


class PillarCalculator:
    """Compute BaZi four pillars from solar birth date/time.

    Usage::

        pillars = PillarCalculator.compute("1990-05-15", "10:30")
        print(pillars.year.gan, pillars.year.zhi)  # e.g. '庚' '午'
    """

    @staticmethod
    def compute(birth_date: str, birth_time: str) -> ComputedPillars:
        """Compute four pillars from birth date and time.

        Args:
            birth_date: Date string ``YYYY-MM-DD``.
            birth_time: Time string ``HH:MM`` (24h).

        Returns:
            ComputedPillars with year/month/day/hour pillars.
        """
        solar = datetime.strptime(f"{birth_date} {birth_time}", "%Y-%m-%d %H:%M")
        hour_int = solar.hour

        # Month ganzhi uses jieqi to determine branch and effective year
        # (handles 立春 year boundary and 节气 month boundaries)
        month_gan, month_zhi, eff_year, eff_year_gan, eff_year_zhi = (
            _month_ganzhi(solar, "")
        )

        # Year ganzhi uses effective year (may differ from calendar year
        # if birth is before 立春)
        year_gan, year_zhi = eff_year_gan, eff_year_zhi

        day_gan, day_zhi = _day_ganzhi(solar)
        hour_gan, hour_zhi = _hour_ganzhi(day_gan, hour_int)

        def _make(gan: str, zhi: str) -> PillarResult:
            return PillarResult(
                gan=gan,
                zhi=zhi,
                wuxing=(STEM_ELEMENT[gan], BRANCH_ELEMENT[zhi]),
            )

        return ComputedPillars(
            year=_make(year_gan, year_zhi),
            month=_make(month_gan, month_zhi),
            day=_make(day_gan, day_zhi),
            hour=_make(hour_gan, hour_zhi),
        )


# ── Internal helpers ────────────────────────────────────────


def _year_ganzhi(year: int) -> tuple[str, str]:
    """Compute year pillar using 1984=甲子 as base."""
    offset = (year - 1984) % 60
    return TIANGAN[offset % 10], DIZHI[offset % 12]


def _month_ganzhi(
    solar_dt: datetime, year_gan: str
) -> tuple[str, str, int, str, str]:
    """Compute month pillar using 节气-based month branch + 五虎遁 stem.

    Args:
        solar_dt: Birth datetime (naive, assumed Beijing time).
        year_gan: Year stem from calendar year (used as fallback).

    Returns:
        ``(month_gan, month_zhi, effective_year, eff_year_gan, eff_year_zhi)``
    """
    from bazi_engine.calculator.jieqi import determine_month_branch

    branch_idx, effective_year = determine_month_branch(solar_dt, solar_dt.year)

    # Recompute year ganzhi with effective year (handles 立春 boundary)
    eff_year_gan, eff_year_zhi = _year_ganzhi(effective_year)

    # 五虎遁: offset = stem index of 寅月 for the effective year stem
    gan_offset = _YEAR_GAN_MONTH_OFFSET.get(eff_year_gan, 0)
    # Count months from 寅月(branch=2): 寅→0, 卯→1, ..., 子→10, 丑→11
    # Uniform modular arithmetic: (branch_idx - 2) % 12 handles all months
    month_offset_from_yin = (branch_idx - 2) % 12
    gan_idx = (gan_offset + month_offset_from_yin) % 10

    return (
        TIANGAN[gan_idx],
        DIZHI[branch_idx],
        effective_year,
        eff_year_gan,
        eff_year_zhi,
    )


def _day_ganzhi(solar_date: datetime) -> tuple[str, str]:
    """Compute day pillar using 1900-01-01=甲戌 as base date."""
    base = datetime(1900, 1, 1)
    delta = (solar_date - base).days
    # 1900-01-01 ≈ 甲戌 (甲=0, 戌=10)
    gan_idx = (0 + delta) % 10
    zhi_idx = (10 + delta) % 12
    return TIANGAN[gan_idx], DIZHI[zhi_idx]


def _hour_ganzhi(day_gan: str, hour: int) -> tuple[str, str]:
    """Compute hour pillar using 五鼠遁 method."""
    # Determine hour branch
    hour_zhi = "子"  # default for 23:00-01:00
    for (start, end), zhi in _HOUR_TO_BRANCH:
        if start <= hour < end:
            hour_zhi = zhi
            break

    gan_offset = _DAY_GAN_HOUR_OFFSET.get(day_gan, 0)
    zhi_offset = DIZHI.index(hour_zhi)
    gan_idx = (gan_offset + zhi_offset) % 10
    return TIANGAN[gan_idx], hour_zhi


# ── Convenience functions (API layer uses these) ────────────


def compute_pillars(birth_date: str, birth_time: str, gender: str) -> dict:
    """Compute four pillars from birth data.

    Args:
        birth_date: ``YYYY-MM-DD``.
        birth_time: ``HH:MM`` (24h).
        gender: ``"male"`` or ``"female"`` (unused for pillar computation).

    Returns:
        Dict with keys ``year``, ``month``, ``day``, ``hour``.
        Each value: ``{"gan": str, "zhi": str, "wuxing": (str, str)}``.
    """
    pillars = PillarCalculator.compute(birth_date, birth_time)
    return {
        "year": {"gan": pillars.year.gan, "zhi": pillars.year.zhi, "wuxing": pillars.year.wuxing},
        "month": {"gan": pillars.month.gan, "zhi": pillars.month.zhi, "wuxing": pillars.month.wuxing},
        "day": {"gan": pillars.day.gan, "zhi": pillars.day.zhi, "wuxing": pillars.day.wuxing},
        "hour": {"gan": pillars.hour.gan, "zhi": pillars.hour.zhi, "wuxing": pillars.hour.wuxing},
    }


def build_pillar_strings(pillars: dict) -> dict[str, str]:
    """Convert pillar dict to two-character strings for ChartParser."""
    return {
        "year": f"{pillars['year']['gan']}{pillars['year']['zhi']}",
        "month": f"{pillars['month']['gan']}{pillars['month']['zhi']}",
        "day": f"{pillars['day']['gan']}{pillars['day']['zhi']}",
        "hour": f"{pillars['hour']['gan']}{pillars['hour']['zhi']}",
    }


def gender_to_chinese(gender: str) -> str:
    """Convert ``'male'``/``'female'`` to ``'男'``/``'女'``."""
    return "男" if gender == "male" else "女"
