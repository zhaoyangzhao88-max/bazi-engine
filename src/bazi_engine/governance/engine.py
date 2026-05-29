"""
GovernanceEngine — Meta-Cognitive Governance Orchestrator.
==========================================================
Coordinates all sub-detectors into a unified governance evaluation.
Monitors (never modifies) inference for:

  - School bias (dominance, weighting lock-in)
  - Narrative hallucination (dramatic language, low-evidence conclusions)
  - Recursive reinforcement (feedback loops, high-frequency rules)
  - Cognitive boundary violations (forbidden terms, absolute conclusions)
  - Uncertainty calibration (evidence strength, disagreement, volatility)

Core API:
  evaluate_governance()     — full governance evaluation → GovernanceReport
  audit_runtime()           — lightweight runtime audit → dict
  detect_cognitive_risk()   — risk-only detection → list[CognitiveRisk]

Design invariant: Governance NEVER modifies inference. It only
monitors, warns, marks risks, and adjusts confidence.
"""

from __future__ import annotations

from datetime import datetime

from bazi_engine.governance.bias import BiasDetector
from bazi_engine.governance.boundary import CognitiveBoundary
from bazi_engine.governance.hallucination import HallucinationDetector
from bazi_engine.governance.models import (
    BiasSignal,
    BoundaryViolation,
    CognitiveRisk,
    GovernanceBand,
    GovernanceReport,
    NarrativeRisk,
    ReinforcementSignal,
    RiskSeverity,
    UncertaintyAssessment,
    UncertaintyLevel,
)
from bazi_engine.governance.reinforcement import ReinforcementGuard
from bazi_engine.governance.uncertainty import UncertaintyEngine


class GovernanceEngine:
    """Meta-Cognitive Governance orchestrator.

    Wraps all governance sub-detectors into a single unified API.
    Every sub-detector is optional — the engine builds defaults
    for any not provided.

    Usage::

        engine = GovernanceEngine()
        report = engine.evaluate_governance(
            consensus_result=consensus,
            narrative_output="...",
        )
        print(report.to_text())
    """

    def __init__(
        self,
        bias_detector: BiasDetector | None = None,
        hallucination_detector: HallucinationDetector | None = None,
        reinforcement_guard: ReinforcementGuard | None = None,
        uncertainty_engine: UncertaintyEngine | None = None,
        cognitive_boundary: CognitiveBoundary | None = None,
        window_size: int = 100,
    ) -> None:
        self._bias_detector = bias_detector or BiasDetector(window_size=window_size)
        self._hallucination_detector = hallucination_detector or HallucinationDetector()
        self._reinforcement_guard = reinforcement_guard or ReinforcementGuard(
            window_size=window_size
        )
        self._uncertainty_engine = uncertainty_engine or UncertaintyEngine()
        self._cognitive_boundary = cognitive_boundary or CognitiveBoundary()

    # ── Main API ────────────────────────────────────────────

    def evaluate_governance(
        self,
        consensus_result: object | None = None,
        narrative_output: str = "",
        temporal_consistency: dict | None = None,
        activation_chains: list[list[str]] | None = None,
        supporting_rules_per_aspect: dict[str, list[str]] | None = None,
        runtime_id: str = "",
    ) -> GovernanceReport:
        """Perform a complete governance evaluation.

        Runs all sub-detectors and aggregates results into a single
        GovernanceReport.

        Args:
            consensus_result: ConsensusResult from ConsensusEngine.
            narrative_output: Final Chinese narrative text.
            temporal_consistency: ``{aspect: consistency_score}``.
            activation_chains: Recent rule activation chains.
            supporting_rules_per_aspect: ``{aspect: [rule_ids]}``.
            runtime_id: Identifier for this runtime session.

        Returns:
            GovernanceReport with complete assessment.
        """
        all_risks: list[CognitiveRisk] = []
        all_bias_signals: list[BiasSignal] = []
        all_narrative_risks: list[NarrativeRisk] = []
        all_reinforcement_signals: list[ReinforcementSignal] = []
        all_boundary_violations: list[BoundaryViolation] = []

        # Derive supporting rules if not provided
        if supporting_rules_per_aspect is None:
            supporting_rules_per_aspect = self._extract_supporting_rules(
                consensus_result
            )

        conclusions = (
            getattr(consensus_result, "aspects", {}) if consensus_result else {}
        )

        # ── 1. Bias detection ──
        bias_signals = self._bias_detector.detect(
            consensus_history=(
                [consensus_result] if consensus_result else None
            ),
        )
        all_bias_signals.extend(bias_signals)
        for signal in bias_signals:
            all_risks.append(
                CognitiveRisk(
                    risk_id=f"bias-{signal.bias_type.value}",
                    category="bias",
                    severity=signal.severity,
                    source="BiasDetector",
                    description=signal.description,
                    affected_schools=(
                        (signal.dominant_school,)
                        if signal.dominant_school
                        else ()
                    ),
                    mitigation="检查学派权重分配，必要时重新校准",
                )
            )

        # ── 2. Hallucination detection ──
        narrative_risks = self._hallucination_detector.detect(
            narrative_output=narrative_output,
            supporting_rules_per_aspect=supporting_rules_per_aspect,
        )
        all_narrative_risks.extend(narrative_risks)
        for risk in narrative_risks:
            all_risks.append(
                CognitiveRisk(
                    risk_id=f"hallucination-{risk.hallucination_type.value}",
                    category="hallucination",
                    severity=risk.severity,
                    source="HallucinationDetector",
                    description=risk.description,
                    affected_aspects=(risk.aspect,) if risk.aspect else (),
                    evidence={"evidence_ratio": risk.evidence_ratio},
                    mitigation="降低该方面置信度，增加证据要求",
                )
            )

        # ── 3. Reinforcement guard ──
        if activation_chains:
            for chain in activation_chains:
                self._reinforcement_guard.record_activation_chain(chain)
        reinforcement_signals = self._reinforcement_guard.detect()
        all_reinforcement_signals.extend(reinforcement_signals)
        for signal in reinforcement_signals:
            all_risks.append(
                CognitiveRisk(
                    risk_id=f"reinforcement-{signal.pattern_id}",
                    category="reinforcement",
                    severity=signal.severity,
                    source="ReinforcementGuard",
                    description=signal.description,
                    evidence={
                        "chain_depth": signal.chain_depth,
                        "frequency": signal.frequency_score,
                    },
                    mitigation="排查规则触发条件，打破反馈循环",
                )
            )

        # ── 4. Boundary enforcement ──
        boundary_violations = self._cognitive_boundary.check(
            conclusions=conclusions,
            narrative_output=narrative_output,
            consensus_result=consensus_result,
        )
        all_boundary_violations.extend(boundary_violations)
        for violation in boundary_violations:
            all_risks.append(
                CognitiveRisk(
                    risk_id=f"boundary-{violation.boundary_id}",
                    category="boundary",
                    severity=violation.severity,
                    source="CognitiveBoundary",
                    description=violation.description,
                    affected_aspects=(violation.aspect,) if violation.aspect else (),
                    mitigation=violation.recommended_action,
                )
            )

        # ── 5. Uncertainty calibration ──
        overall_uncertainty = self._uncertainty_engine.calibrate_overall(
            consensus_result=consensus_result,
            temporal_results=temporal_consistency,
        )
        per_aspect_uncertainty = self._uncertainty_engine.calibrate_per_aspect(
            consensus_result=consensus_result,
            temporal_consistency=temporal_consistency,
        )

        # ── 6. Compute composite scores ──
        school_bias_score = self._compute_bias_score(all_bias_signals)
        hallucination_risk_score = self._compute_hallucination_score(
            all_narrative_risks
        )
        reinforcement_risk_score = self._compute_reinforcement_score(
            all_reinforcement_signals
        )
        boundary_risk_score = self._compute_boundary_score(all_boundary_violations)

        cognitive_risk_score = (
            0.30 * school_bias_score
            + 0.30 * hallucination_risk_score
            + 0.20 * reinforcement_risk_score
            + 0.20 * boundary_risk_score
        )

        # Temporal integrity from temporal consistency
        temporal_integrity_score = 1.0
        if temporal_consistency:
            temporal_integrity_score = sum(temporal_consistency.values()) / max(
                1, len(temporal_consistency)
            )

        narrative_consistency_score = max(0.0, 1.0 - hallucination_risk_score)

        overall = self._compute_overall_governance_score(
            cognitive_risk_score=cognitive_risk_score,
            temporal_integrity_score=temporal_integrity_score,
            narrative_consistency_score=narrative_consistency_score,
            overall_uncertainty=overall_uncertainty,
        )

        # ── 7. Governance band ──
        band = self._classify_band(overall, cognitive_risk_score)

        # ── 8. Recommended confidence modifier ──
        conf_modifier = self._compute_confidence_modifier(
            cognitive_risk_score, overall_uncertainty, band
        )

        # ── 9. Build actions and warnings ──
        recommended_actions = self._build_recommendations(
            all_bias_signals,
            all_narrative_risks,
            all_reinforcement_signals,
            all_boundary_violations,
            overall_uncertainty,
            band,
        )
        critical_warnings = self._build_critical_warnings(
            all_risks, band, conf_modifier
        )

        return GovernanceReport(
            overall_governance_score=round(overall, 4),
            cognitive_risk_score=round(cognitive_risk_score, 4),
            hallucination_risk_score=round(hallucination_risk_score, 4),
            school_bias_score=round(school_bias_score, 4),
            temporal_integrity_score=round(temporal_integrity_score, 4),
            narrative_consistency_score=round(narrative_consistency_score, 4),
            reinforcement_risk_score=round(reinforcement_risk_score, 4),
            governance_band=band,
            risks=tuple(all_risks),
            bias_signals=tuple(all_bias_signals),
            narrative_risks=tuple(all_narrative_risks),
            reinforcement_signals=tuple(all_reinforcement_signals),
            boundary_violations=tuple(all_boundary_violations),
            overall_uncertainty=overall_uncertainty,
            per_aspect_uncertainty=per_aspect_uncertainty,
            recommended_confidence_modifier=round(conf_modifier, 4),
            recommended_actions=tuple(recommended_actions),
            critical_warnings=tuple(critical_warnings),
            runtime_id=runtime_id,
            evaluated_at=datetime.now().isoformat(),
        )

    def audit_runtime(
        self,
        consensus_result: object | None = None,
        narrative_output: str = "",
    ) -> dict:
        """Perform a lightweight runtime audit.

        Returns a dict suitable for logging/monitoring without the
        full GovernanceReport overhead.
        """
        audit: dict = {
            "timestamp": datetime.now().isoformat(),
            "checks": {},
        }

        # Quick bias check
        if consensus_result:
            bias = self._bias_detector.detect(
                consensus_history=[consensus_result],
            )
            audit["checks"]["bias"] = {
                "signals": len(bias),
                "critical": sum(
                    1 for b in bias if b.severity == RiskSeverity.CRITICAL
                ),
            }

        # Quick hallucination check
        if narrative_output:
            halluc = self._hallucination_detector.detect_dramatic_language(
                narrative_output
            )
            audit["checks"]["hallucination"] = {
                "signals": len(halluc),
                "dramatic_score": max(
                    (r.dramatic_language_score for r in halluc), default=0
                ),
            }

        # Quick reinforcement check
        reinf = self._reinforcement_guard.detect()
        audit["checks"]["reinforcement"] = {
            "signals": len(reinf),
            "cycles": sum(1 for r in reinf if r.cycle_detected),
        }

        # Overall audit verdict
        total_signals = sum(
            audit["checks"].get(c, {}).get("signals", 0)
            for c in ["bias", "hallucination", "reinforcement"]
        )
        audit["verdict"] = (
            "clean"
            if total_signals == 0
            else "attention"
            if total_signals <= 2
            else "warning"
        )

        return audit

    def detect_cognitive_risk(
        self,
        consensus_result: object | None = None,
        narrative_output: str = "",
    ) -> list[CognitiveRisk]:
        """Detect cognitive risks only (lightweight, no full report)."""
        risks: list[CognitiveRisk] = []

        # Bias
        if consensus_result:
            bias_signals = self._bias_detector.detect(
                consensus_history=[consensus_result],
            )
            for s in bias_signals:
                risks.append(
                    CognitiveRisk(
                        risk_id=f"bias-{s.bias_type.value}",
                        category="bias",
                        severity=s.severity,
                        source="BiasDetector",
                        description=s.description,
                        mitigation="检查学派权重",
                    )
                )

        # Hallucination
        if narrative_output:
            narrative_risks = self._hallucination_detector.detect_dramatic_language(
                narrative_output
            )
            for r in narrative_risks:
                risks.append(
                    CognitiveRisk(
                        risk_id=f"hallucination-{r.hallucination_type.value}",
                        category="hallucination",
                        severity=r.severity,
                        source="HallucinationDetector",
                        description=r.description,
                        mitigation="降低置信度",
                    )
                )

        # Reinforcement
        reinf_signals = self._reinforcement_guard.detect()
        for s in reinf_signals:
            risks.append(
                CognitiveRisk(
                    risk_id=f"reinforcement-{s.pattern_id}",
                    category="reinforcement",
                    severity=s.severity,
                    source="ReinforcementGuard",
                    description=s.description,
                    mitigation="排查递归触发",
                )
            )

        return risks

    # ── History management ──

    def record_activation_chain(self, chain: list[str]) -> None:
        """Record an activation chain for future reinforcement checks."""
        self._reinforcement_guard.record_activation_chain(chain)

    # ── Helpers ──

    @staticmethod
    def _extract_supporting_rules(
        consensus_result: object | None,
    ) -> dict[str, list[str]]:
        """Extract supporting rule IDs per aspect from consensus."""
        if consensus_result is None:
            return {}
        conclusions = getattr(consensus_result, "conclusions", {})
        rules: dict[str, list[str]] = {}
        for aspect, concl_list in conclusions.items():
            for c in concl_list:
                sr = getattr(c, "supporting_rules", [])
                if sr:
                    if aspect not in rules:
                        rules[aspect] = []
                    rules[aspect].extend(sr)
        return rules

    @staticmethod
    def _compute_bias_score(signals: list[BiasSignal]) -> float:
        """Compute 0-1 bias risk score from signals."""
        if not signals:
            return 0.0
        severity_weights = {
            RiskSeverity.LOW: 0.25,
            RiskSeverity.MEDIUM: 0.50,
            RiskSeverity.HIGH: 0.75,
            RiskSeverity.CRITICAL: 1.0,
        }
        scores = [
            severity_weights.get(s.severity, 0.25)
            * (s.dominance_ratio * 0.7 + min(1.0, len(s.school_vote_distribution)) * 0.3)
            for s in signals
        ]
        return min(1.0, sum(scores) / max(1, len(signals)))

    @staticmethod
    def _compute_hallucination_score(risks: list[NarrativeRisk]) -> float:
        """Compute 0-1 hallucination risk score."""
        if not risks:
            return 0.0
        severity_weights = {
            RiskSeverity.LOW: 0.25,
            RiskSeverity.MEDIUM: 0.50,
            RiskSeverity.HIGH: 0.75,
            RiskSeverity.CRITICAL: 1.0,
        }
        scores = [
            severity_weights.get(r.severity, 0.25)
            * (
                (1 - r.evidence_ratio) * 0.6
                + r.dramatic_language_score * 0.4
            )
            for r in risks
        ]
        return min(1.0, sum(scores) / max(1, len(risks)))

    @staticmethod
    def _compute_reinforcement_score(
        signals: list[ReinforcementSignal],
    ) -> float:
        """Compute 0-1 reinforcement risk score."""
        if not signals:
            return 0.0
        severity_weights = {
            RiskSeverity.LOW: 0.25,
            RiskSeverity.MEDIUM: 0.50,
            RiskSeverity.HIGH: 0.75,
            RiskSeverity.CRITICAL: 1.0,
        }
        scores = [
            severity_weights.get(s.severity, 0.25)
            * (
                s.frequency_score * 0.5
                + (1.0 if s.cycle_detected else 0.0) * 0.5
            )
            for s in signals
        ]
        return min(1.0, sum(scores) / max(1, len(signals)))

    @staticmethod
    def _compute_boundary_score(
        violations: list[BoundaryViolation],
    ) -> float:
        """Compute 0-1 boundary violation risk score."""
        if not violations:
            return 0.0
        severity_weights = {
            RiskSeverity.LOW: 0.20,
            RiskSeverity.MEDIUM: 0.50,
            RiskSeverity.HIGH: 0.75,
            RiskSeverity.CRITICAL: 1.0,
        }
        scores = [severity_weights.get(v.severity, 0.5) for v in violations]
        return min(1.0, sum(scores) / max(1, len(violations)))

    @staticmethod
    def _compute_overall_governance_score(
        cognitive_risk_score: float,
        temporal_integrity_score: float,
        narrative_consistency_score: float,
        overall_uncertainty: UncertaintyAssessment | None,
    ) -> float:
        """Compute weighted overall governance score.

        Weights:
          cognitive_risk (inv):     0.40
          temporal_integrity:       0.20
          narrative_consistency:    0.25
          uncertainty_confidence:   0.15
        """
        cognitive_safety = max(0.0, 1.0 - cognitive_risk_score)
        uncertainty_confidence = (
            overall_uncertainty.confidence_score if overall_uncertainty else 0.5
        )

        score = (
            0.40 * cognitive_safety
            + 0.20 * temporal_integrity_score
            + 0.25 * narrative_consistency_score
            + 0.15 * uncertainty_confidence
        )
        return max(0.0, min(1.0, score))

    @staticmethod
    def _classify_band(overall: float, cognitive_risk: float) -> GovernanceBand:
        """Classify overall governance band."""
        if cognitive_risk > 0.7:
            return GovernanceBand.INTERVENTION
        if cognitive_risk > 0.5 or overall < 0.4:
            return GovernanceBand.WARNING
        if cognitive_risk > 0.3 or overall < 0.6:
            return GovernanceBand.CAUTION
        return GovernanceBand.HEALTHY

    @staticmethod
    def _compute_confidence_modifier(
        cognitive_risk_score: float,
        overall_uncertainty: UncertaintyAssessment | None,
        band: GovernanceBand,
    ) -> float:
        """Compute how much to reduce confidence (-0.5 to 0)."""
        modifier = 0.0

        # Risk-based reduction
        if cognitive_risk_score > 0.5:
            modifier -= cognitive_risk_score * 0.4

        # Uncertainty-based reduction
        if overall_uncertainty:
            if overall_uncertainty.uncertainty_level == UncertaintyLevel.SPECULATIVE:
                modifier -= 0.3
            elif (
                overall_uncertainty.uncertainty_level
                == UncertaintyLevel.HIGHLY_UNCERTAIN
            ):
                modifier -= 0.2
            elif overall_uncertainty.uncertainty_level == UncertaintyLevel.UNCERTAIN:
                modifier -= 0.1

        # Band-based reduction
        if band == GovernanceBand.INTERVENTION:
            modifier = min(modifier, -0.4)
        elif band == GovernanceBand.WARNING:
            modifier = min(modifier, -0.2)

        return max(-0.5, modifier)

    @staticmethod
    def _build_recommendations(
        bias_signals: list[BiasSignal],
        narrative_risks: list[NarrativeRisk],
        reinforcement_signals: list[ReinforcementSignal],
        boundary_violations: list[BoundaryViolation],
        overall_uncertainty: UncertaintyAssessment | None,
        band: GovernanceBand,
    ) -> list[str]:
        """Build human-readable recommended actions."""
        recs: list[str] = []

        if bias_signals:
            dominant = [
                s
                for s in bias_signals
                if s.bias_type.value == "school_dominance"
            ]
            if dominant:
                recs.append("学派主导倾向检测到，建议重新校准学派权重平衡")

        if narrative_risks:
            critical = [
                r
                for r in narrative_risks
                if r.severity in (RiskSeverity.HIGH, RiskSeverity.CRITICAL)
            ]
            if critical:
                recs.append(
                    f"检测到{len(critical)}项严重叙事风险，"
                    "建议降低相关方面置信度并补充证据"
                )

        if reinforcement_signals:
            cycles = [s for s in reinforcement_signals if s.cycle_detected]
            if cycles:
                recs.append(
                    f"检测到{len(cycles)}个规则反馈循环，建议排查递归激活链"
                )

        if boundary_violations:
            recs.append(
                f"检测到{len(boundary_violations)}项认知边界违规，"
                "建议标记风险或降权"
            )

        if overall_uncertainty and overall_uncertainty.uncertainty_level != UncertaintyLevel.STABLE:
            recs.append(
                f"系统不确定性等级={overall_uncertainty.uncertainty_level.value}，"
                "建议告知用户存在不确定性"
            )

        if band == GovernanceBand.INTERVENTION:
            recs.insert(
                0, "⚠ 系统认知风险严重超标，建议暂停自动推理，进行人工审查"
            )

        if not recs:
            recs.append("当前无特殊建议，系统运行正常")

        return recs

    @staticmethod
    def _build_critical_warnings(
        risks: list[CognitiveRisk],
        band: GovernanceBand,
        conf_modifier: float,
    ) -> list[str]:
        """Build critical warning messages."""
        warnings: list[str] = []

        critical_risks = [r for r in risks if r.severity == RiskSeverity.CRITICAL]
        for r in critical_risks:
            warnings.append(f"[严重] {r.description}")

        if band == GovernanceBand.INTERVENTION:
            warnings.append("[严重] 系统进入INTERVENTION状态，认知安全不可接受")

        if conf_modifier <= -0.4:
            warnings.append(
                f"[严重] 建议置信度大幅降低({conf_modifier:+.2f})，结论可靠性存疑"
            )

        return warnings
