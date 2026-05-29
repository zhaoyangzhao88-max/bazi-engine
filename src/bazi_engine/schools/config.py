"""
SchoolConfig — Immutable school profile defining cognitive personality.
========================================================================
Each school has independent:
  - Body strength algorithm preferences
  - Pattern assessment methodology
  - Climate adjustment strategy
  - Meta-rule priority ordering
  - Consensus voting weight
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SchoolConfig:
    """Immutable school cognitive profile."""

    name: str  # Internal key, e.g. "xu_leyu"
    display_name: str  # Chinese display, e.g. "徐乐吾"
    description: str = ""  # Human-readable description
    consensus_weight: float = 1.0  # Voting weight in consensus
    meta_rule_preferences: tuple[str, ...] = ()  # Ordered meta-rule IDs


# ── Predefined school profiles ──

SCHOOL_XU_LEYU = SchoolConfig(
    name="xu_leyu",
    display_name="徐乐吾",
    description="子平派：格局+调候，扶抑法为正格首选。干多不如根重，重视通根与得令。",
    consensus_weight=1.0,
    meta_rule_preferences=("climate_overrides_pattern",),
)

SCHOOL_LIANG = SchoolConfig(
    name="liang_xiangrun",
    display_name="梁湘润",
    description="三轨+金不换：调候为急，调候优先于格局。格vs局二分，建禄阳刃可能格局休废。",
    consensus_weight=1.0,
    meta_rule_preferences=("climate_overrides_pattern",),
)

SCHOOL_YUAN = SchoolConfig(
    name="yuan_shushan",
    display_name="袁树珊",
    description="命宫+小限+十六字法：食神泄秀为药非病，重视命宫小限影响。",
    consensus_weight=1.0,
    meta_rule_preferences=("sha_yin_priority_over_shi_zhi",),
)

SCHOOL_WEI = SchoolConfig(
    name="wei_qianli",
    display_name="韦千里",
    description="八步法+转角论：极简主义，八字分轻重先后，不设过度调整。",
    consensus_weight=1.0,
    meta_rule_preferences=(),
)

SCHOOL_REGISTRY: dict[str, SchoolConfig] = {
    "xu_leyu": SCHOOL_XU_LEYU,
    "liang_xiangrun": SCHOOL_LIANG,
    "yuan_shushan": SCHOOL_YUAN,
    "wei_qianli": SCHOOL_WEI,
}
