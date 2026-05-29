"""
XuLeyuCompiler — 子平派 (徐乐吾)
==================================
Core methodology:
  - 格局+调候, 扶抑法为正格首选
  - 身旺: 干多不如根重 (roots weighted more than stem allies)
  - Pattern: standard 格局 classification with climate urgency check
  - Climate: 穷通宝鉴 standard
  - Threshold: ≥2.8 for 身旺
"""

from __future__ import annotations

from bazi_engine.models.fact import FactSource, FactType
from bazi_engine.schools.base import (
    BodyStrengthResult,
    ClimateResult,
    PatternResult,
    SchoolCompiler,
)


class XuLeyuCompiler(SchoolCompiler):
    """子平派 compiler — 徐乐吾 methodology."""

    def compute_body_strength(self) -> BodyStrengthResult:
        score = self._get_raw("身旺得分") or 0.0
        is_supported = self._get_raw("得月令")
        root_count = self._get_raw("通根数")

        adjusted = float(score)
        parts = [f"raw={score}"]

        # 干多不如根重: roots matter more than stem count
        if root_count and root_count >= 2:
            adjusted += 0.5
            parts.append(f"根重+0.5(roots={root_count})")
        if root_count is not None and root_count == 0 and not is_supported:
            adjusted -= 0.5
            parts.append("无根失令-0.5")

        is_strong = adjusted >= 2.8
        parts.append(f"adj={adjusted}→{'身旺' if is_strong else '身弱'}")

        level = _score_to_level(adjusted, strong_threshold=2.8)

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
        needs_climate = self._get_raw("需调候") or False

        explanation = f"子平: pattern={pattern_type}, climate_needed={needs_climate}"
        if needs_climate:
            explanation += " → 调候为急"

        # Check cong-ge
        is_cong_ge = False
        cong_ge_type = ""
        cong_possible = self._get_school_fact("从格可能")
        if cong_possible:
            cong_sha = self._get_school_fact("从杀格")
            cong_cai = self._get_school_fact("从财格")
            if cong_sha:
                is_cong_ge = True
                cong_ge_type = "从杀格"
            elif cong_cai:
                is_cong_ge = True
                cong_ge_type = "从财格"

        return PatternResult(
            pattern_type=pattern_type,
            pattern_god=pattern_god,
            is_cong_ge=is_cong_ge,
            cong_ge_type=cong_ge_type,
            explanation=explanation,
        )

    def apply_climate_rules(self) -> ClimateResult:
        needs_climate = self._get_raw("需调候") or False
        needs_bing = self._get_raw("需丙火") or False
        needs_gui = self._get_raw("需癸水") or False
        month_branch = self._get_raw("月令") or ""
        day_stem = self._get_raw("日主") or ""

        climate_detail = ""
        if needs_bing:
            climate_detail = "→需丙火暖局"
        elif needs_gui:
            climate_detail = "→需癸水润局"
        else:
            climate_detail = "→无需特殊调候"

        return ClimateResult(
            needs_climate=needs_climate,
            needs_warm=needs_bing,
            needs_cool=needs_gui,
            explanation=f"穷通宝鉴: {day_stem}{month_branch}月{climate_detail}",
        )

    def compile_derived_facts(self) -> None:
        # Body strength
        body = self.compute_body_strength()
        self._add_fact(
            f"fact.{self.school_name}.body_strong",
            "身旺",
            FactType.ENUM,
            "身旺" if body.is_strong else "身弱",
            confidence=0.75,
            deps=("fact.strength_score", "fact.season_support", "fact.root_count"),
            explanation=body.explanation,
        )
        self._add_fact(
            f"fact.{self.school_name}.strength_level",
            "身强弱等级",
            FactType.ENUM,
            body.level,
            confidence=0.70,
            deps=(f"fact.{self.school_name}.body_strong",),
            explanation=f"子平派判定: {body.level} (adjusted={body.adjusted_score})",
        )

        # Pattern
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

        # Climate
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
        climate = self.apply_climate_rules()
        if climate.needs_climate:
            self._add_fact(
                f"fact.{self.school_name}.meta.climate_priority",
                "调候优先于格局",
                FactType.BOOLEAN,
                True,
                confidence=0.90,
                source=FactSource.META,
                deps=("fact.needs_climate",),
                explanation="子平派(徐乐吾): 调候为急, 调候优先于格局用神",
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
