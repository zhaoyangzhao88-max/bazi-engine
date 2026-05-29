"""
UncertaintyEngine — Calibrated uncertainty assessment.
======================================================
Introduces AI uncertainty calibration. The system must be able to say
"我不确定" rather than always forcing conclusions.

Uncertainty bands:
  - STABLE: High evidence, multi-school agreement
  - UNCERTAIN: Some disagreement or weak evidence
  - HIGHLY_UNCERTAIN: Major disagreement, evidence gaps
  - SPECULATIVE: Barely supported, mostly conjecture
"""

from __future__ import annotations

from bazi_engine.governance.models import UncertaintyAssessment, UncertaintyLevel


class UncertaintyEngine:
    """Calibrates uncertainty for system outputs.

    Combines evidence strength, school disagreement, and volatility
    into a calibrated uncertainty level.

    Usage::

        engine = UncertaintyEngine()
        assessment = engine.calibrate_overall(consensus_result=consensus)
    """

    STABLE_CONFIDENCE_THRESHOLD = 0.70
    UNCERTAIN_CONFIDENCE_THRESHOLD = 0.50
    HIGHLY_UNCERTAIN_THRESHOLD = 0.30

    def calibrate_overall(
        self,
        consensus_result: object | None = None,
        temporal_results: dict | None = None,
        trace_completeness: float = 1.0,
    ) -> UncertaintyAssessment:
        """Calibrate overall uncertainty."""
        evidence = self._compute_evidence_strength("", consensus_result)
        disagreement = self._compute_disagreement("", consensus_result)

        confidence = (
            evidence * 0.5
            + (1.0 - disagreement) * 0.3
            + trace_completeness * 0.2
        )

        level, reasons, gaps = self._classify(confidence, evidence, disagreement)

        return UncertaintyAssessment(
            aspect="",
            uncertainty_level=level,
            confidence_score=round(confidence, 4),
            evidence_strength=round(evidence, 4),
            disagreement_factor=round(disagreement, 4),
            volatility_factor=0.0,
            reasons=reasons,
            data_gaps=gaps,
        )

    def calibrate_per_aspect(
        self,
        consensus_result: object | None = None,
        temporal_consistency: dict | None = None,
    ) -> dict[str, UncertaintyAssessment]:
        """Calibrate uncertainty for each aspect."""
        results: dict[str, UncertaintyAssessment] = {}

        aspects = self._get_aspects(consensus_result)
        for aspect in aspects:
            evidence = self._compute_evidence_strength(aspect, consensus_result)
            disagreement = self._compute_disagreement(aspect, consensus_result)
            volatility = 0.0
            if temporal_consistency and aspect in temporal_consistency:
                volatility = 1.0 - temporal_consistency[aspect]

            confidence = (
                evidence * 0.4
                + (1.0 - disagreement) * 0.35
                + (1.0 - volatility) * 0.25
            )

            level, reasons, gaps = self._classify(confidence, evidence, disagreement)

            results[aspect] = UncertaintyAssessment(
                aspect=aspect,
                uncertainty_level=level,
                confidence_score=round(confidence, 4),
                evidence_strength=round(evidence, 4),
                disagreement_factor=round(disagreement, 4),
                volatility_factor=round(volatility, 4),
                reasons=reasons,
                data_gaps=gaps,
            )

        return results

    # ── Helpers ──

    @staticmethod
    def _compute_evidence_strength(
        aspect: str, consensus_result: object | None
    ) -> float:
        """Compute evidence strength from supporting rules."""
        if consensus_result is None:
            return 0.5

        conclusions = getattr(consensus_result, "conclusions", {})
        if not conclusions:
            return 0.5

        total_supporting = 0
        total_aspects = 0
        for asp, concl_list in conclusions.items():
            if aspect and asp != aspect:
                continue
            total_aspects += 1
            for c in concl_list:
                sr = getattr(c, "supporting_rules", [])
                total_supporting += len(sr)

        if total_aspects == 0:
            return 0.5

        # Normalize: 4+ rules per aspect = strong evidence
        avg_rules = total_supporting / total_aspects
        return min(1.0, avg_rules / 4.0)

    @staticmethod
    def _compute_disagreement(
        aspect: str, consensus_result: object | None
    ) -> float:
        """Compute school disagreement factor (0=no disagreement, 1=full)."""
        if consensus_result is None:
            return 0.0

        agreement = getattr(consensus_result, "agreement", {})
        if not agreement:
            return 0.0

        disagreement_scores = []
        for asp, ag_level in agreement.items():
            if aspect and asp != aspect:
                continue
            if "四家一致" in ag_level or "全部一致" in ag_level:
                disagreement_scores.append(0.0)
            elif "三家一致" in ag_level:
                disagreement_scores.append(0.25)
            elif "两两分歧" in ag_level:
                disagreement_scores.append(0.50)
            else:
                disagreement_scores.append(0.75)

        if not disagreement_scores:
            return 0.0
        return sum(disagreement_scores) / len(disagreement_scores)

    @staticmethod
    def _get_aspects(consensus_result: object | None) -> list[str]:
        """Get list of aspects from consensus."""
        if consensus_result is None:
            return []
        return list(getattr(consensus_result, "aspects", {}).keys())

    @staticmethod
    def _classify(
        confidence: float,
        evidence: float,
        disagreement: float,
    ) -> tuple[UncertaintyLevel, tuple[str, ...], tuple[str, ...]]:
        """Classify uncertainty level and build reasons/gaps."""
        reasons: list[str] = []
        gaps: list[str] = []

        if disagreement > 0.5:
            reasons.append("学派间存在较大分歧")
        if evidence < 0.3:
            reasons.append("支持证据不足")
            gaps.append("需要更多规则匹配以增强证据")

        if confidence >= 0.70:
            level = UncertaintyLevel.STABLE
        elif confidence >= 0.50:
            level = UncertaintyLevel.UNCERTAIN
            if not reasons:
                reasons.append("证据和共识处于中等水平")
        elif confidence >= 0.30:
            level = UncertaintyLevel.HIGHLY_UNCERTAIN
            if not reasons:
                reasons.append("证据薄弱且存在分歧")
        else:
            level = UncertaintyLevel.SPECULATIVE
            if not reasons:
                reasons.append("结论几乎无可靠支撑")

        return level, tuple(reasons), tuple(gaps)
