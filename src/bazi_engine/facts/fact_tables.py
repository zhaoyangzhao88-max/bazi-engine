"""
查找表 — Shared lookup tables for fact compilation.
====================================================
Stem/branch/element mappings and ten-god computation.
"""

from __future__ import annotations

from bazi_engine.constants import (
    STEM_ELEMENT,
    BRANCH_ELEMENT,
    WUXING_SHENG,
    WUXING_KE,
    ALL_SCHOOLS,
)

# ── Branch primary stem (本气) ──────────────────────────────

BRANCH_PRIMARY_STEM: dict[str, str] = {
    "寅": "甲", "卯": "乙", "巳": "丙", "午": "丁",
    "辰": "戊", "未": "己", "戌": "戊", "丑": "己",
    "申": "庚", "酉": "辛", "亥": "壬", "子": "癸",
}

# ── Yin/Yang stem sets ─────────────────────────────────────

YANG_STEMS: set[str] = {"甲", "丙", "戊", "庚", "壬"}
YIN_STEMS: set[str] = {"乙", "丁", "己", "辛", "癸"}


# ── Ten-god lookup table ───────────────────────────────────

_TEN_GOD_TABLE: dict[tuple[str, str], str] = {}


def _build_ten_god_table() -> None:
    """Build the full 10×10 ten-god lookup table."""
    stems = list("甲乙丙丁戊己庚辛壬癸")
    ten_gods = ["比肩", "劫财", "食神", "伤官", "正财", "偏财", "正官", "七杀", "正印", "偏印"]
    elements: dict[str, tuple[str, str]] = {
        "甲": ("木", "阳"), "乙": ("木", "阴"),
        "丙": ("火", "阳"), "丁": ("火", "阴"),
        "戊": ("土", "阳"), "己": ("土", "阴"),
        "庚": ("金", "阳"), "辛": ("金", "阴"),
        "壬": ("水", "阳"), "癸": ("水", "阴"),
    }

    for day in stems:
        for target in stems:
            d_elem, d_yin = elements[day]
            t_elem, t_yin = elements[target]
            same_yin = d_yin == t_yin

            if day == target:
                idx = 0
            elif d_elem == t_elem and not same_yin:
                idx = 1
            elif WUXING_SHENG[d_elem] == t_elem and same_yin:
                idx = 2
            elif WUXING_SHENG[d_elem] == t_elem and not same_yin:
                idx = 3
            elif WUXING_KE[d_elem] == t_elem and not same_yin:
                idx = 4
            elif WUXING_KE[d_elem] == t_elem and same_yin:
                idx = 5
            elif WUXING_KE[t_elem] == d_elem and not same_yin:
                idx = 6
            elif WUXING_KE[t_elem] == d_elem and same_yin:
                idx = 7
            elif WUXING_SHENG[t_elem] == d_elem and not same_yin:
                idx = 8
            elif WUXING_SHENG[t_elem] == d_elem and same_yin:
                idx = 9
            else:
                idx = 0
            _TEN_GOD_TABLE[(day, target)] = ten_gods[idx]


_build_ten_god_table()


def get_ten_god(day_stem: str, target_stem: str) -> str:
    """Look up the ten-god relationship between two stems."""
    return _TEN_GOD_TABLE.get((day_stem, target_stem), "")


def get_branch_primary_stem(branch: str) -> str:
    """Get the primary hidden stem (本气) of a branch."""
    return BRANCH_PRIMARY_STEM.get(branch, "")


def is_yang_stem(stem: str) -> bool:
    """Check if a stem is yang."""
    return stem in YANG_STEMS
