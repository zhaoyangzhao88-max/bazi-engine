"""
DaYun direction rules — deterministic gender + year stem → direction mapping.
=============================================================================
阳年男、阴年女 → FORWARD (顺行)
阴年男、阳年女 → BACKWARD (逆行)
"""

from __future__ import annotations

from enum import Enum

from bazi_engine.constants import YANG_STEMS, YIN_STEMS


class FlowDirection(Enum):
    """大运顺逆 direction."""

    FORWARD = "forward"
    BACKWARD = "backward"


def resolve_direction(gender: str, year_stem: str) -> FlowDirection:
    """Determine 大运 direction (顺行/逆行) from gender and year heavenly stem.

    Args:
        gender: "male" or "female"
        year_stem: The heavenly stem of the year pillar (天干).

    Returns:
        FlowDirection.FORWARD or FlowDirection.BACKWARD

    Raises:
        ValueError: If gender or year_stem is invalid.
    """
    if gender not in ("male", "female"):
        raise ValueError(f"Invalid gender: '{gender}'. Must be 'male' or 'female'.")

    if year_stem not in YANG_STEMS and year_stem not in YIN_STEMS:
        raise ValueError(f"Invalid heavenly stem: '{year_stem}'.")

    is_yang = year_stem in YANG_STEMS
    is_male = gender == "male"

    # 阳年男 or 阴年女 → FORWARD
    # 阴年男 or 阳年女 → BACKWARD
    if (is_yang and is_male) or (not is_yang and not is_male):
        return FlowDirection.FORWARD
    return FlowDirection.BACKWARD


def direction_to_chinese(direction: FlowDirection) -> str:
    """Convert FlowDirection to Chinese label."""
    if direction == FlowDirection.FORWARD:
        return "顺行"
    return "逆行"
