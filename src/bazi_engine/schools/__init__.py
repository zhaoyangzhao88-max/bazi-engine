"""Four Schools system — per-school compilers + consensus engine."""

from bazi_engine.schools.base import (
    BodyStrengthResult,
    ClimateResult,
    PatternResult,
    SchoolCompiler,
)
from bazi_engine.schools.config import (
    SCHOOL_LIANG,
    SCHOOL_REGISTRY,
    SCHOOL_WEI,
    SCHOOL_XU_LEYU,
    SCHOOL_YUAN,
    SchoolConfig,
)
from bazi_engine.schools.consensus import ConsensusEngine, ConsensusResult
from bazi_engine.schools.result import SchoolInferenceResult
from bazi_engine.schools.runtime import SchoolRuntime

__all__ = [
    "SchoolCompiler",
    "BodyStrengthResult",
    "ClimateResult",
    "PatternResult",
    "SchoolConfig",
    "SCHOOL_XU_LEYU",
    "SCHOOL_LIANG",
    "SCHOOL_YUAN",
    "SCHOOL_WEI",
    "SCHOOL_REGISTRY",
    "SchoolInferenceResult",
    "ConsensusEngine",
    "ConsensusResult",
    "SchoolRuntime",
]
