"""
事实类型系统与规范事实结构
============================
FactType enum, FactSource enum, and BaseFact frozen dataclass.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ── FactType ────────────────────────────────────────────────


class FactType(Enum):
    """Canonical fact type classification.

    Six types instead of boolean-only because BaZi facts are inherently
    multi-dimensional:

    - 身旺 is a gradient (弱→中和→旺), not a binary
    - 五行力量 is a vector: {木:3, 火:2, ...}
    - 格局 is an enum from ~30 constrained patterns
    - Confidence needs PROBABILITY (0-1) vs SCALAR (unbounded)
    """

    BOOLEAN = "boolean"
    SCALAR = "scalar"
    ENUM = "enum"
    VECTOR = "vector"
    PROBABILITY = "probability"
    RANGE = "range"


# ── Per-type validators ─────────────────────────────────────


def _validate_boolean(value: Any) -> bool:
    return isinstance(value, bool)


def _validate_scalar(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return not (math.isnan(value) or math.isinf(value))
    return False


def _validate_enum(value: Any) -> bool:
    return isinstance(value, str) and len(value) > 0


def _validate_vector(value: Any) -> bool:
    if not isinstance(value, dict) or len(value) == 0:
        return False
    return all(
        isinstance(k, str) and isinstance(v, (int, float)) and not isinstance(v, bool)
        for k, v in value.items()
    )


def _validate_probability(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return 0.0 <= float(value) <= 1.0
    return False


def _validate_range(value: Any) -> bool:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        return False
    a, b = value
    if isinstance(a, bool) or isinstance(b, bool):
        return False
    if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return False
    if math.isnan(a) or math.isnan(b) or math.isinf(a) or math.isinf(b):
        return False
    return a <= b


_VALIDATORS: dict[FactType, Any] = {
    FactType.BOOLEAN: _validate_boolean,
    FactType.SCALAR: _validate_scalar,
    FactType.ENUM: _validate_enum,
    FactType.VECTOR: _validate_vector,
    FactType.PROBABILITY: _validate_probability,
    FactType.RANGE: _validate_range,
}

_DEFAULTS: dict[FactType, Any] = {
    FactType.BOOLEAN: False,
    FactType.SCALAR: 0.0,
    FactType.ENUM: "",
    FactType.VECTOR: dict,
    FactType.PROBABILITY: 0.0,
    FactType.RANGE: (0.0, 0.0),
}


def validate_fact_value(fact_type: FactType, value: Any) -> bool:
    """Validate that *value* conforms to *fact_type*."""
    validator = _VALIDATORS.get(fact_type)
    return validator(value) if validator else False


def default_for_type(fact_type: FactType) -> Any:
    """Return the default value for a given FactType."""
    default = _DEFAULTS.get(fact_type)
    return default() if callable(default) else default


# ── FactSource ──────────────────────────────────────────────


class FactSource(Enum):
    """Fact provenance tier.

    RAW      → Direct from BaziChart (天干, 地支, …)
    COMPILED → Structural computation (counts, stats)
    DERIVED  → Inferred from other facts (身旺, 用神, …)
    META     → Priority, school corrections, overrides
    """

    RAW = "raw"
    COMPILED = "compiled"
    DERIVED = "derived"
    META = "meta"


# ── BaseFact ────────────────────────────────────────────────


@dataclass(frozen=True)
class BaseFact:
    """Immutable, strongly-typed fact with provenance and dependency tracking.

    Facts are computed once, frozen, then read-only during rule evaluation.
    """

    id: str
    """Globally unique fact ID, e.g. 'fact.day_stem', 'fact.xu_lewu.body_strength'."""

    canonical_symbol: str
    """Normalized Chinese term, e.g. '身旺', '正官格'."""

    fact_type: FactType
    """Type classifier for the value domain."""

    value: Any
    """Actual fact value, type-checked against fact_type."""

    confidence: float = 1.0
    """Certainty in [0.0, 1.0]."""

    source: FactSource = FactSource.RAW
    """Provenance tier."""

    derived_from: tuple[str, ...] = ()
    """IDs of parent facts (empty for RAW)."""

    school_namespace: str | None = None
    """None for school-agnostic facts; '徐乐吾' etc. for school-specific."""

    explanation: str = ""
    """Human-readable derivation trace."""

    metadata: dict[str, Any] = field(default_factory=dict)
    """Extensible metadata."""

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("BaseFact.id must not be empty")
        if not self.canonical_symbol:
            raise ValueError("BaseFact.canonical_symbol must not be empty")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be in [0, 1], got {self.confidence}")
        if not validate_fact_value(self.fact_type, self.value):
            raise ValueError(
                f"Value {self.value!r} does not match fact_type {self.fact_type}"
            )
        if self.source == FactSource.RAW and self.derived_from:
            raise ValueError(
                f"RAW fact '{self.id}' must have empty derived_from, got {self.derived_from}"
            )
        if self.source in (FactSource.DERIVED, FactSource.META) and not self.derived_from:
            raise ValueError(
                f"{self.source.value.upper()} fact '{self.id}' must have derived_from"
            )

    # ── Helpers ─────────────────────────────────────────────

    def is_school_agnostic(self) -> bool:
        """True if this fact is not tied to any school."""
        return self.school_namespace is None

    def is_school_specific(self) -> bool:
        """True if this fact belongs to a specific school."""
        return self.school_namespace is not None

    def is_raw(self) -> bool:
        return self.source == FactSource.RAW

    def is_derived(self) -> bool:
        return self.source in (FactSource.DERIVED, FactSource.COMPILED)

    def to_dict(self) -> dict:
        """Serialize to plain dict."""
        return {
            "id": self.id,
            "canonical_symbol": self.canonical_symbol,
            "fact_type": self.fact_type.value,
            "value": self.value,
            "confidence": round(self.confidence, 4),
            "source": self.source.value,
            "derived_from": list(self.derived_from),
            "school_namespace": self.school_namespace,
            "explanation": self.explanation,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, d: dict) -> BaseFact:
        """Deserialize from dict."""
        return cls(
            id=d["id"],
            canonical_symbol=d["canonical_symbol"],
            fact_type=FactType(d["fact_type"]),
            value=d["value"],
            confidence=d.get("confidence", 1.0),
            source=FactSource(d.get("source", "raw")),
            derived_from=tuple(d.get("derived_from", [])),
            school_namespace=d.get("school_namespace"),
            explanation=d.get("explanation", ""),
            metadata=d.get("metadata", {}),
        )

    def __repr__(self) -> str:
        ns = f" [{self.school_namespace}]" if self.school_namespace else ""
        return (
            f"BaseFact(id={self.id!r}, symbol={self.canonical_symbol!r}, "
            f"type={self.fact_type.value}, value={self.value!r}, "
            f"conf={self.confidence:.2f}, source={self.source.value}{ns})"
        )
