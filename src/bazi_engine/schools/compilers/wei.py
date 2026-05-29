"""
WeiCompiler — 韦千里
=======================
Core methodology:
  - 八步法+转角论: 极简主义
  - 身旺: pure score threshold at 3.0, no adjustments
  - Pattern: simplified classification
  - Climate: conditional (not always overriding)
  - Meta: minimalist — no special meta-rules
  - Threshold: ≥3.0 for 身旺
"""

from __future__ import annotations

from bazi_engine.models.fact import FactType
from bazi_engine.schools.base import (
    BodyStrengthResult,
    ClimateResult,
    PatternResult,
    SchoolCompiler,
)


class WeiCompiler(SchoolCompiler):
    """韦千里 compiler — 八步法+转角论 methodology."""

    def compute_body_strength(self) -> BodyStrengthResult:
        score = self._get_raw("身旺得分") or 0.0

        # 八步法: pure score, no adjustments
        adjusted = float(score)
        is_strong = adjusted >= 3.0

        level = _score_to_level(adjusted, strong_threshold=3.0)

        return BodyStrengthResult(
            raw_score=float(score),
            adjusted_score=adjusted,
            is_strong=is_strong,
            level=level,
            explanation=f"八步法极简: raw={score}→{'身旺' if is_strong else '身弱'}",
        )

    def assess_pattern(self) -> PatternResult:
        pattern_type = self._get_raw("格局类型") or ""
        pattern_god = self._get_raw("格神候选") or ""

        explanation = f"八步法简化: pattern={pattern_type}"

        return PatternResult(
            pattern_type=pattern_type,
            pattern_god=pattern_god,
            explanation=explanation,
        )

    def apply_climate_rules(self) -> ClimateResult:
        needs_climate = self._get_raw("需调候") or False
        needs_bing = self._get_raw("需丙火") or False
        needs_gui = self._get_raw("需癸水") or False
        month_branch = self._get_raw("月令") or ""
        day_stem = self._get_raw("日主") or ""

        # 韦千里: conditional climate — not always overriding
        explanation = f"条件调候: {day_stem}{month_branch}月"
        if needs_bing:
            explanation += "→可考虑丙火(非强制)"
        elif needs_gui:
            explanation += "→可考虑癸水(非强制)"
        else:
            explanation += "→无需调候"

        return ClimateResult(
            needs_climate=needs_climate,
            needs_warm=needs_bing,
            needs_cool=needs_gui,
            explanation=explanation,
        )

    def compile_derived_facts(self) -> None:
        body = self.compute_body_strength()
        self._add_fact(
            f"fact.{self.school_name}.body_strong",
            "身旺",
            FactType.ENUM,
            "身旺" if body.is_strong else "身弱",
            confidence=0.75,
            deps=("fact.strength_score",),
            explanation=body.explanation,
        )
        self._add_fact(
            f"fact.{self.school_name}.strength_level",
            "身强弱等级",
            FactType.ENUM,
            body.level,
            confidence=0.70,
            deps=(f"fact.{self.school_name}.body_strong",),
            explanation=f"韦千里判定: {body.level}",
        )

        pattern = self.assess_pattern()
        self._add_fact(
            f"fact.{self.school_name}.pattern_assessment",
            "格局评估",
            FactType.ENUM,
            pattern.pattern_type,
            confidence=0.70,
            deps=("fact.pattern_type", "fact.pattern_god_raw"),
            explanation=pattern.explanation,
        )

        climate = self.apply_climate_rules()
        self._add_fact(
            f"fact.{self.school_name}.climate_needed",
            "需调候",
            FactType.BOOLEAN,
            climate.needs_climate,
            confidence=0.70,
            deps=("fact.month_branch", "fact.day_stem"),
            explanation=climate.explanation,
        )

    def compile_meta_facts(self) -> None:
        # 韦千里: minimalist — no special meta-rules
        pass


def _score_to_level(score: float, strong_threshold: float) -> str:
    """Convert a body strength score to a level string."""
    if score <= 0.5:
        return "极弱"
    elif score <= 1.5:
        return "偏弱"
    elif score < strong_threshold:
        return "中和"
    elif score < 5.0:
        return "偏旺"
    elif score < 7.0:
        return "旺"
    return "极旺"
