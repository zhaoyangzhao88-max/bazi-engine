"""
bazi_engine.governance — Meta-Cognitive Governance Engine.
==========================================================
Monitors inference for cognitive risks without modifying results.

Sub-modules:
  - models:         All dataclasses and enums
  - engine:         GovernanceEngine orchestrator
  - bias:           BiasDetector (school dominance)
  - hallucination:  HallucinationDetector (dramatic language, low evidence)
  - reinforcement:  ReinforcementGuard (recursive activation, feedback loops)
  - boundary:       CognitiveBoundary (forbidden terms, absolute conclusions)
  - uncertainty:    UncertaintyEngine (calibrated uncertainty bands)
"""

from bazi_engine.governance.bias import BiasDetector
from bazi_engine.governance.boundary import CognitiveBoundary
from bazi_engine.governance.engine import GovernanceEngine
from bazi_engine.governance.hallucination import HallucinationDetector
from bazi_engine.governance.models import (
    BiasSignal,
    BiasType,
    BoundaryViolation,
    CognitiveRisk,
    GovernanceBand,
    GovernanceReport,
    HallucinationType,
    NarrativeRisk,
    ReinforcementSignal,
    RiskSeverity,
    UncertaintyAssessment,
    UncertaintyLevel,
)
from bazi_engine.governance.reinforcement import ReinforcementGuard
from bazi_engine.governance.uncertainty import UncertaintyEngine

__all__ = [
    # Orchestrator
    "GovernanceEngine",
    # Sub-detectors
    "BiasDetector",
    "CognitiveBoundary",
    "HallucinationDetector",
    "ReinforcementGuard",
    "UncertaintyEngine",
    # Models
    "BiasSignal",
    "BiasType",
    "BoundaryViolation",
    "CognitiveRisk",
    "GovernanceBand",
    "GovernanceReport",
    "HallucinationType",
    "NarrativeRisk",
    "ReinforcementSignal",
    "RiskSeverity",
    "UncertaintyAssessment",
    "UncertaintyLevel",
]
