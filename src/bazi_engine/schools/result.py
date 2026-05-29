"""
SchoolInferenceResult — Per-school inference output dataclass.
===============================================================
Complete inference output for one school, including fact graph,
matches, body strength, pattern type, and climate assessment.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from bazi_engine.facts.fact_graph import FactGraph

if TYPE_CHECKING:
    from bazi_engine.engine.runtime import RuleMatchResult


@dataclass
class SchoolInferenceResult:
    """Complete inference output for one school."""

    school_name: str = ""  # "xu_leyu"
    school_display: str = ""  # "徐乐吾"
    fact_graph: FactGraph | None = None
    raw_matches: list[RuleMatchResult] = field(default_factory=list)
    resolved_matches: list[RuleMatchResult] = field(default_factory=list)
    body_strength: str = ""  # "身旺" | "身弱" | "中和"
    pattern_type: str = ""  # "正官格" etc.
    body_strength_level: str = ""  # "偏旺" etc.
    climate_needed: bool = False
    matched_count: int = 0
    resolved_count: int = 0

    def to_dict(self) -> dict:
        return {
            "school_name": self.school_name,
            "school_display": self.school_display,
            "body_strength": self.body_strength,
            "pattern_type": self.pattern_type,
            "body_strength_level": self.body_strength_level,
            "climate_needed": self.climate_needed,
            "matched_count": self.matched_count,
            "resolved_count": self.resolved_count,
            "matches": [m.to_dict() for m in self.resolved_matches],
        }
