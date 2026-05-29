"""
LiangCompiler — 梁湘润
=========================
Core methodology:
  - 三轨+金不换: 调候为急 (climate ALWAYS takes precedence)
  - 格vs局二分: 三合三会取局逆用
  - 格局休废: 建禄/阳刃月令可能导致格局无法成立
  - 身旺: climate > strength, penalty for pattern_god match issues
  - Threshold: ≥2.5 for 身旺 (lowest of all schools)
"""

from __future__ import annotations

from bazi_engine.models.fact import FactSource, FactType
from bazi_engine.schools.base import (
    BodyStrengthResult,
    ClimateResult,
    PatternResult,
    SchoolCompiler,
)


class LiangCompiler(SchoolCompiler):
    """梁湘润 compiler — 三轨+金不换 methodology."""

    def compute_body_strength(self) -> BodyStrengthResult:
        score = self._get_raw("身旺得分") or 0.0
        is_supported = self._get_raw("得月令")
        root_count = self._get_raw("通根数")
        pattern_god = self._get_raw("格神候选") or ""

        adjusted = float(score)
        parts = [f"raw={score}"]

        # 格局休废: if pattern god is 比肩 or 劫财 and no season support,
        # the pattern may be "wasted" → strength penalty
        if pattern_god in ("比肩", "劫财") and not is_supported:
            adjusted -= 1.0
            parts.append(f"格局休废-1.0(pattern_god={pattern_god},no_season)")
        if root_count is not None and root_count == 0 and not is_supported:
            adjusted -= 0.5
            parts.append("无根失令-0.5")

        is_strong = adjusted >= 2.5
        parts.append(f"adj={adjusted}→{'身旺' if is_strong else '身弱'}")

        level = _score_to_level(adjusted, strong_threshold=2.5)

        return BodyStrengthResult(
            raw_score=float(score),
            adjusted_score=adjusted,
            is_strong=is_strong,
            level=level,
            explanation="; ".join(parts),
        )

    def assess_pattern(self) -> PatternResult:
        pattern_type = self._get_raw("格局类型") or ""
        pattern_god = self._get_raw("格神候选") or ""

        explanation = f"梁湘润: pattern={pattern_type}"
        if pattern_god in ("比肩", "劫财"):
            explanation += " → 建禄/阳刃: 格局休废可能 (需进一步三合三会判断)"
            explanation += " | 三合三会取局逆用逻辑待展开"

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

        # 梁湘润: 调候为急 — climate ALWAYS supreme
        explanation = f"调候为急: {day_stem}{month_branch}月"
        if needs_bing:
            explanation += "→需丙火暖局(最高优先级)"
        elif needs_gui:
            explanation += "→需癸水润局(最高优先级)"
        else:
            explanation += "→调候不急"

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
            deps=(
                "fact.strength_score",
                "fact.season_support",
                "fact.root_count",
                "fact.pattern_god_raw",
            ),
            explanation=body.explanation,
        )
        self._add_fact(
            f"fact.{self.school_name}.strength_level",
            "身强弱等级",
            FactType.ENUM,
            body.level,
            confidence=0.70,
            deps=(f"fact.{self.school_name}.body_strong",),
            explanation=f"梁湘润判定: {body.level} (adjusted={body.adjusted_score})",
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
        # 梁湘润: 调候为急 — climate ALWAYS trumps pattern
        climate = self.apply_climate_rules()
        if climate.needs_climate:
            self._add_fact(
                f"fact.{self.school_name}.meta.climate_priority",
                "调候优先于格局",
                FactType.BOOLEAN,
                True,
                confidence=0.95,
                source=FactSource.META,
                deps=("fact.needs_climate",),
                explanation="梁湘润(三轨): 调候为急, 调候永远优先于格局判断",
            )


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
