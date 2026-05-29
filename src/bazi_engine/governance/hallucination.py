"""
HallucinationDetector — Narrative hallucination detection.
===========================================================
Detects when the system generates unsupported, dramatic, or
fabricated life narratives ("玄学小说化").
"""

from __future__ import annotations

import re

from bazi_engine.governance.models import HallucinationType, NarrativeRisk, RiskSeverity


# Dramatic / sensational terms that signal "小说化"
DRAMATIC_TERMS = [
    "必定", "必然", "注定", "绝对", "必会", "铁定",
    "一生命运", "终生", "一辈子", "永远",
    "大富大贵", "一贫如洗", "家破人亡",
    "必定离婚", "必定破产", "必定早逝",
    "天降横祸", "飞来横财", "一夜暴富",
    "万劫不复", "无可救药", "穷途末路",
    "命中注定", "注定无子",
]

# High-stakes life conclusions that require strong evidence
HIGH_STAKES_CONCLUSIONS = [
    "离婚", "破产", "早逝", "夭折", "绝症",
    "牢狱", "横死", "凶死", "孤寡", "无后",
    "破家", "败业", "大凶", "大灾",
]


class HallucinationDetector:
    """Detects hallucinated / unsupported narrative content.

    Core principle: the system must not invent dramatic life stories
    when rule evidence is insufficient.

    Usage::

        detector = HallucinationDetector()
        risks = detector.detect(
            narrative_output="...",
            supporting_rules_per_aspect={"婚姻": [...]},
        )
    """

    MIN_EVIDENCE_RATIO = 0.50
    MAX_NARRATIVE_RATIO = 3.0
    MIN_RULES_FOR_HIGH_STAKES = 3

    def __init__(self) -> None:
        self._dramatic_pattern = re.compile(
            "|".join(re.escape(t) for t in DRAMATIC_TERMS),
            re.IGNORECASE,
        )
        self._high_stakes_pattern = re.compile(
            "|".join(re.escape(t) for t in HIGH_STAKES_CONCLUSIONS),
            re.IGNORECASE,
        )

    def detect(
        self,
        narrative_output: str = "",
        supporting_rules_per_aspect: dict | None = None,
    ) -> list[NarrativeRisk]:
        """Detect all narrative risks."""
        risks: list[NarrativeRisk] = []

        if not narrative_output:
            return risks

        # 1. Dramatic language detection
        dramatic_risks = self.detect_dramatic_language(narrative_output)
        risks.extend(dramatic_risks)

        # 2. Low-evidence high-stakes conclusions
        if supporting_rules_per_aspect:
            evidence_risks = self._detect_low_evidence_conclusions(
                narrative_output, supporting_rules_per_aspect
            )
            risks.extend(evidence_risks)

        return risks

    def detect_dramatic_language(self, text: str) -> list[NarrativeRisk]:
        """Detect dramatic/sensational language in text."""
        risks: list[NarrativeRisk] = []
        matches = self._dramatic_pattern.findall(text)

        if matches:
            dramatic_score = min(1.0, len(matches) / 5.0)
            severity = RiskSeverity.LOW
            if dramatic_score > 0.6:
                severity = RiskSeverity.HIGH
            elif dramatic_score > 0.3:
                severity = RiskSeverity.MEDIUM

            risks.append(
                NarrativeRisk(
                    hallucination_type=HallucinationType.DRAMATIC_EXPANSION,
                    severity=severity,
                    description=f"检测到{len(matches)}处戏剧化用语: {', '.join(matches[:3])}",
                    narrative_snippet=matches[0] if matches else "",
                    dramatic_language_score=dramatic_score,
                )
            )

        return risks

    def _detect_low_evidence_conclusions(
        self,
        narrative_output: str,
        supporting_rules: dict[str, list[str]],
    ) -> list[NarrativeRisk]:
        """Detect high-stakes conclusions with insufficient evidence."""
        risks: list[NarrativeRisk] = []

        for aspect, rules in supporting_rules.items():
            rule_count = len(rules)
            # Check if the narrative mentions high-stakes conclusions for this aspect
            high_stakes_matches = self._high_stakes_pattern.findall(
                narrative_output
            )
            if high_stakes_matches and rule_count < self.MIN_RULES_FOR_HIGH_STAKES:
                evidence_ratio = rule_count / self.MIN_RULES_FOR_HIGH_STAKES
                risks.append(
                    NarrativeRisk(
                        hallucination_type=HallucinationType.LOW_EVIDENCE_CONCLUSION,
                        severity=RiskSeverity.MEDIUM,
                        description=(
                            f"方面'{aspect}'涉及高风险结论({', '.join(high_stakes_matches[:2])})，"
                            f"但仅有{rule_count}条规则支持(需≥{self.MIN_RULES_FOR_HIGH_STAKES})"
                        ),
                        aspect=aspect,
                        supporting_rule_count=rule_count,
                        required_rule_count=self.MIN_RULES_FOR_HIGH_STAKES,
                        evidence_ratio=evidence_ratio,
                    )
                )

        return risks
