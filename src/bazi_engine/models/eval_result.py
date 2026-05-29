"""
求值结果 — EvalResult
======================
Standard return value from AST node evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class EvalResult:
    """Result of evaluating a single AST condition node.

    Attributes:
        matched: Whether the condition matched.
        confidence: Confidence in [0.0, 1.0].
        evidence: Human-readable evidence strings.
        children: Sub-node results (for tree visualization).
        resolved_facts: Fact IDs consulted during evaluation.
    """

    matched: bool
    confidence: float
    evidence: list[str] = field(default_factory=list)
    children: dict[str, EvalResult] | None = None
    resolved_facts: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "matched": self.matched,
            "confidence": round(self.confidence, 4),
            "evidence": self.evidence,
            "children": (
                {k: v.to_dict() for k, v in self.children.items()}
                if self.children
                else None
            ),
            "resolved_facts": self.resolved_facts,
        }
