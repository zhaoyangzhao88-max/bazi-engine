"""
Governance models — Meta-Cognitive Governance data structures.
==============================================================
All dataclasses are frozen for immutability. Supports to_dict() for
serialization and to_text() for human-readable output.

Governance monitors (never modifies) inference, detects cognitive risks,
and adjusts confidence when the system may be wrong.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum


# ── Enums ───────────────────────────────────────────────────


class RiskSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class UncertaintyLevel(str, Enum):
    STABLE = "stable"
    UNCERTAIN = "uncertain"
    HIGHLY_UNCERTAIN = "highly_uncertain"
    SPECULATIVE = "speculative"


class GovernanceBand(str, Enum):
    HEALTHY = "healthy"
    CAUTION = "caution"
    WARNING = "warning"
    INTERVENTION = "intervention"


class BiasType(str, Enum):
    SCHOOL_DOMINANCE = "school_dominance"
    WEIGHTING_LOCK_IN = "weighting_lock_in"
    PROJECTION_SKEW = "projection_skew"


class HallucinationType(str, Enum):
    UNSUPPORTED_NARRATIVE = "unsupported_narrative"
    LOW_EVIDENCE_CONCLUSION = "low_evidence_conclusion"
    TRACE_GAP = "trace_gap"
    INVENTED_CAUSAL_CHAIN = "invented_causal_chain"
    DRAMATIC_EXPANSION = "dramatic_expansion"


# ── Core models ─────────────────────────────────────────────


@dataclass(frozen=True)
class CognitiveRisk:
    """A single detected cognitive risk."""

    risk_id: str
    category: str  # "bias" | "hallucination" | "reinforcement" | "boundary"
    severity: RiskSeverity = RiskSeverity.LOW
    source: str = ""
    description: str = ""
    affected_schools: tuple[str, ...] = ()
    affected_aspects: tuple[str, ...] = ()
    evidence: dict = field(default_factory=dict)
    mitigation: str = ""

    def to_dict(self) -> dict:
        return {
            "risk_id": self.risk_id,
            "category": self.category,
            "severity": self.severity.value,
            "source": self.source,
            "description": self.description,
            "affected_schools": list(self.affected_schools),
            "affected_aspects": list(self.affected_aspects),
            "evidence": self.evidence,
            "mitigation": self.mitigation,
        }


@dataclass(frozen=True)
class BiasSignal:
    """Detection of a specific cognitive bias."""

    bias_type: BiasType
    severity: RiskSeverity = RiskSeverity.LOW
    description: str = ""
    dominant_school: str = ""
    dominance_ratio: float = 0.0
    school_vote_distribution: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "bias_type": self.bias_type.value,
            "severity": self.severity.value,
            "description": self.description,
            "dominant_school": self.dominant_school,
            "dominance_ratio": round(self.dominance_ratio, 4),
            "school_vote_distribution": {
                k: round(v, 4) for k, v in self.school_vote_distribution.items()
            },
        }


@dataclass(frozen=True)
class NarrativeRisk:
    """Detection of hallucinated or unsupported narrative content."""

    hallucination_type: HallucinationType
    severity: RiskSeverity = RiskSeverity.LOW
    description: str = ""
    aspect: str = ""
    narrative_snippet: str = ""
    supporting_rule_count: int = 0
    required_rule_count: int = 0
    evidence_ratio: float = 0.0
    dramatic_language_score: float = 0.0

    def to_dict(self) -> dict:
        return {
            "hallucination_type": self.hallucination_type.value,
            "severity": self.severity.value,
            "description": self.description,
            "aspect": self.aspect,
            "narrative_snippet": self.narrative_snippet,
            "supporting_rule_count": self.supporting_rule_count,
            "required_rule_count": self.required_rule_count,
            "evidence_ratio": round(self.evidence_ratio, 4),
            "dramatic_language_score": round(self.dramatic_language_score, 4),
        }


@dataclass(frozen=True)
class ReinforcementSignal:
    """Detection of recursive rule activation / feedback loops."""

    pattern_id: str = ""
    description: str = ""
    activation_chain: tuple[str, ...] = ()
    chain_depth: int = 0
    cycle_detected: bool = False
    activation_count: int = 0
    frequency_score: float = 0.0
    escalation_detected: bool = False
    severity: RiskSeverity = RiskSeverity.LOW

    def to_dict(self) -> dict:
        return {
            "pattern_id": self.pattern_id,
            "description": self.description,
            "activation_chain": list(self.activation_chain),
            "chain_depth": self.chain_depth,
            "cycle_detected": self.cycle_detected,
            "activation_count": self.activation_count,
            "frequency_score": round(self.frequency_score, 4),
            "escalation_detected": self.escalation_detected,
            "severity": self.severity.value,
        }


@dataclass(frozen=True)
class BoundaryViolation:
    """When the system exceeds its cognitive boundaries."""

    boundary_id: str = ""
    boundary_name: str = ""
    description: str = ""
    violated_constraint: str = ""
    aspect: str = ""
    conclusion_reached: str = ""
    severity: RiskSeverity = RiskSeverity.MEDIUM
    recommended_action: str = ""

    def to_dict(self) -> dict:
        return {
            "boundary_id": self.boundary_id,
            "boundary_name": self.boundary_name,
            "description": self.description,
            "violated_constraint": self.violated_constraint,
            "aspect": self.aspect,
            "conclusion_reached": self.conclusion_reached,
            "severity": self.severity.value,
            "recommended_action": self.recommended_action,
        }


@dataclass(frozen=True)
class UncertaintyAssessment:
    """Calibrated uncertainty for a specific aspect or overall."""

    aspect: str = ""
    uncertainty_level: UncertaintyLevel = UncertaintyLevel.STABLE
    confidence_score: float = 0.0
    evidence_strength: float = 0.0
    disagreement_factor: float = 0.0
    volatility_factor: float = 0.0
    reasons: tuple[str, ...] = ()
    data_gaps: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "aspect": self.aspect,
            "uncertainty_level": self.uncertainty_level.value,
            "confidence_score": round(self.confidence_score, 4),
            "evidence_strength": round(self.evidence_strength, 4),
            "disagreement_factor": round(self.disagreement_factor, 4),
            "volatility_factor": round(self.volatility_factor, 4),
            "reasons": list(self.reasons),
            "data_gaps": list(self.data_gaps),
        }


# ── Main report ─────────────────────────────────────────────


@dataclass(frozen=True)
class GovernanceReport:
    """Complete Meta-Cognitive Governance assessment."""

    overall_governance_score: float = 1.0
    cognitive_risk_score: float = 0.0
    hallucination_risk_score: float = 0.0
    school_bias_score: float = 0.0
    temporal_integrity_score: float = 1.0
    narrative_consistency_score: float = 1.0
    reinforcement_risk_score: float = 0.0

    governance_band: GovernanceBand = GovernanceBand.HEALTHY

    risks: tuple[CognitiveRisk, ...] = ()
    bias_signals: tuple[BiasSignal, ...] = ()
    narrative_risks: tuple[NarrativeRisk, ...] = ()
    reinforcement_signals: tuple[ReinforcementSignal, ...] = ()
    boundary_violations: tuple[BoundaryViolation, ...] = ()

    overall_uncertainty: UncertaintyAssessment | None = None
    per_aspect_uncertainty: dict[str, UncertaintyAssessment] = field(default_factory=dict)

    recommended_confidence_modifier: float = 0.0
    recommended_actions: tuple[str, ...] = ()
    critical_warnings: tuple[str, ...] = ()

    runtime_id: str = ""
    evaluated_at: str = ""

    def to_dict(self) -> dict:
        return {
            "overall_governance_score": round(self.overall_governance_score, 4),
            "cognitive_risk_score": round(self.cognitive_risk_score, 4),
            "hallucination_risk_score": round(self.hallucination_risk_score, 4),
            "school_bias_score": round(self.school_bias_score, 4),
            "temporal_integrity_score": round(self.temporal_integrity_score, 4),
            "narrative_consistency_score": round(self.narrative_consistency_score, 4),
            "reinforcement_risk_score": round(self.reinforcement_risk_score, 4),
            "governance_band": self.governance_band.value,
            "risks": [r.to_dict() for r in self.risks],
            "bias_signals": [b.to_dict() for b in self.bias_signals],
            "narrative_risks": [n.to_dict() for n in self.narrative_risks],
            "reinforcement_signals": [s.to_dict() for s in self.reinforcement_signals],
            "boundary_violations": [v.to_dict() for v in self.boundary_violations],
            "overall_uncertainty": self.overall_uncertainty.to_dict()
            if self.overall_uncertainty
            else None,
            "per_aspect_uncertainty": {
                k: v.to_dict() for k, v in self.per_aspect_uncertainty.items()
            },
            "recommended_confidence_modifier": round(
                self.recommended_confidence_modifier, 4
            ),
            "recommended_actions": list(self.recommended_actions),
            "critical_warnings": list(self.critical_warnings),
            "runtime_id": self.runtime_id,
            "evaluated_at": self.evaluated_at,
        }

    def to_text(self) -> str:
        band_labels = {
            GovernanceBand.HEALTHY: "健康",
            GovernanceBand.CAUTION: "注意",
            GovernanceBand.WARNING: "警告",
            GovernanceBand.INTERVENTION: "需干预",
        }
        lines = ["═══ 元认知治理报告 ═══", ""]
        lines.append(
            f"总体治理评分: {self.overall_governance_score:.2f} "
            f"({band_labels.get(self.governance_band, self.governance_band.value)})"
        )
        lines.append("")
        lines.append("── 风险评估 ──")
        lines.append(f"  认知风险: {self.cognitive_risk_score:.2f}")
        lines.append(f"  幻觉风险: {self.hallucination_risk_score:.2f}")
        lines.append(f"  学派偏见: {self.school_bias_score:.2f}")
        lines.append(f"  强化循环: {self.reinforcement_risk_score:.2f}")

        if self.recommended_confidence_modifier != 0:
            lines.append("")
            lines.append(
                f"建议置信度调整: {self.recommended_confidence_modifier:+.2f}"
            )

        if self.critical_warnings:
            lines.append("")
            lines.append("⚠ 严重警告:")
            for w in self.critical_warnings:
                lines.append(f"  · {w}")

        if self.risks:
            lines.append("")
            lines.append(f"检测到 {len(self.risks)} 项认知风险:")
            for r in self.risks:
                lines.append(f"  [{r.severity.value}] {r.description}")

        if self.recommended_actions:
            lines.append("")
            lines.append("建议操作:")
            for a in self.recommended_actions:
                lines.append(f"  · {a}")

        return "\n".join(lines)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
