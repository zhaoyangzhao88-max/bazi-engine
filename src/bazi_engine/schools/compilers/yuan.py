"""
YuanCompiler — 袁树珊
========================
Core methodology:
  - 命宫+小限+十六字法
  - 食神泄秀=药 (not disease): 食伤泄秀在失令时加分
  - Pattern: includes MingGong/XiaoXian influence (stub for now)
  - Climate: 穷通宝鉴 standard
  - Threshold: ≥3.0 for 身旺
"""

from __future__ import annotations

from bazi_engine.models.fact import FactSource, FactType
from bazi_engine.schools.base import (
    BodyStrengthResult,
    ClimateResult,
    PatternResult,
    SchoolCompiler,
)


class YuanCompiler(SchoolCompiler):
    """袁树珊 compiler — 命宫+小限+十六字法 methodology."""

    def compute_body_strength(self) -> BodyStrengthResult:
        score = self._get_raw("身旺得分") or 0.0
        is_supported = self._get_raw("得月令")
        root_count = self._get_raw("通根数")

        # 食神泄秀=药: count 食神+伤官, if present and no season support → bonus
        shi_shen = self._get_raw("食神") or 0
        shang_guan = self._get_raw("伤官数") or 0

        adjusted = float(score)
        parts = [f"raw={score}"]

        if (shi_shen + shang_guan) > 0 and not is_supported:
            adjusted += 0.5
            parts.append(f"食伤泄秀+0.5(食神={shi_shen},伤官={shang_guan})")
        if root_count is not None and root_count == 0 and not is_supported:
            adjusted -= 0.5
            parts.append("无根失令-0.5")

        is_strong = adjusted >= 3.0
        parts.append(f"adj={adjusted}→{'身旺' if is_strong else '身弱'}")

        level = _score_to_level(adjusted, strong_threshold=3.0)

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

        # 命宫+小限 influence (not yet integrated in static mode)
        explanation = f"袁树珊: pattern={pattern_type} (命宫/小限待集成)"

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

        climate_detail = ""
        if needs_bing:
            climate_detail = "→需丙火"
        elif needs_gui:
            climate_detail = "→需癸水"
        else:
            climate_detail = "→无需特殊调候"

        return ClimateResult(
            needs_climate=needs_climate,
            needs_warm=needs_bing,
            needs_cool=needs_gui,
            explanation=f"穷通宝鉴(袁树珊): {day_stem}{month_branch}月{climate_detail}",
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
                "fact.食神",
                "fact.伤官数",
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
            explanation=f"袁树珊判定: {body.level} (adjusted={body.adjusted_score})",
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
        # 袁树珊: sha_yin priority (杀印优先于食制)
        sha_yin = self._get_raw("杀印相生可能")
        shi_zhi = self._get_raw("食神制杀可能")

        if sha_yin and shi_zhi:
            self._add_fact(
                f"fact.{self.school_name}.meta.sha_yin_priority",
                "杀印优先于食制",
                FactType.BOOLEAN,
                True,
                confidence=0.65,
                source=FactSource.META,
                deps=(
                    "fact.sha_yin_xiang_sheng_possible",
                    "fact.shi_shen_zhi_sha_possible",
                ),
                explanation="袁树珊: 杀印相生优先于食神制杀",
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
