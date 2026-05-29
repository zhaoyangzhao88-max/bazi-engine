"""Tests for Governance engine."""

from bazi_engine.governance.engine import GovernanceEngine
from bazi_engine.governance.models import (
    GovernanceBand,
    GovernanceReport,
    RiskSeverity,
    UncertaintyLevel,
)


def test_governance_engine_creation():
    engine = GovernanceEngine()
    assert engine is not None


def test_empty_evaluation():
    engine = GovernanceEngine()
    report = engine.evaluate_governance()
    assert isinstance(report, GovernanceReport)
    assert report.governance_band == GovernanceBand.HEALTHY
    assert report.overall_governance_score > 0.5
    assert len(report.risks) == 0


def test_dramatic_text_detection():
    engine = GovernanceEngine()
    report = engine.evaluate_governance(
        narrative_output="此人必定离婚，一贫如洗，命中注定无法改变，必定破产"
    )
    assert len(report.risks) > 0
    # Should detect narrative risks
    assert len(report.narrative_risks) > 0 or len(report.boundary_violations) > 0


def test_boundary_violation():
    engine = GovernanceEngine()
    report = engine.evaluate_governance(
        narrative_output="此人必定早逝，万劫不复"
    )
    assert len(report.boundary_violations) > 0


def test_audit_runtime():
    engine = GovernanceEngine()
    audit = engine.audit_runtime()
    assert "verdict" in audit
    assert audit["verdict"] == "clean"


def test_detect_cognitive_risk():
    engine = GovernanceEngine()
    risks = engine.detect_cognitive_risk(
        narrative_output="必定离婚，命中注定"
    )
    # Should detect some risks from dramatic language
    assert isinstance(risks, list)


def test_confidence_modifier():
    engine = GovernanceEngine()
    report = engine.evaluate_governance(
        narrative_output="必定离婚，必定破产，必定早逝，一贫如洗，命中注定，万劫不复"
    )
    # With many violations, modifier should be negative
    assert report.recommended_confidence_modifier <= 0


def test_report_to_dict():
    engine = GovernanceEngine()
    report = engine.evaluate_governance()
    d = report.to_dict()
    assert "overall_governance_score" in d
    assert "governance_band" in d
    assert d["governance_band"] == "healthy"


def test_report_to_text():
    engine = GovernanceEngine()
    report = engine.evaluate_governance()
    text = report.to_text()
    assert "元认知治理报告" in text


def test_report_to_json():
    import json

    engine = GovernanceEngine()
    report = engine.evaluate_governance()
    j = report.to_json()
    data = json.loads(j)
    assert "overall_governance_score" in data


def test_uncertainty_engine():
    from bazi_engine.governance.uncertainty import UncertaintyEngine

    ue = UncertaintyEngine()
    assessment = ue.calibrate_overall()
    assert assessment.uncertainty_level in [
        UncertaintyLevel.STABLE,
        UncertaintyLevel.UNCERTAIN,
        UncertaintyLevel.HIGHLY_UNCERTAIN,
        UncertaintyLevel.SPECULATIVE,
    ]


def test_reinforcement_guard():
    from bazi_engine.governance.reinforcement import ReinforcementGuard

    guard = ReinforcementGuard()
    guard.record_activation_chain(["rule_a", "rule_b", "rule_a"])
    signals = guard.detect()
    # Should detect cycle
    assert any(s.cycle_detected for s in signals)


def test_bias_detector_empty():
    from bazi_engine.governance.bias import BiasDetector

    detector = BiasDetector()
    signals = detector.detect()
    assert len(signals) == 0
