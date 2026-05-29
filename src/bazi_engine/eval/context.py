"""
求值上下文 — EvalContext
========================
Central environment passed during AST evaluation.
Carries chart, FactGraph, matched/disabled rules.
"""

from __future__ import annotations

from typing import Any

from bazi_engine.models.chart import BaziChart


class EvalContext:
    """Evaluation context — mutable state container for AST evaluation.

    Carries:
      - chart: current BaziChart
      - fact_graph: compiled FactGraph (read-only after compilation)
      - fact_space: legacy dict fallback (for backward compat during migration)
      - matched_rules: rule_id → confidence of already-matched rules
      - disabled_rules: set of rule_ids blocked by meta-rules

    Design principles:
      - All mutable state centralized here
      - Supports chart swapping for temporal overlay (大运/流年)
      - fact_graph is frozen after compilation; fact_space is a mutable fallback
    """

    def __init__(
        self,
        chart: BaziChart | None = None,
        fact_graph: Any | None = None,
        fact_space: dict[str, Any] | None = None,
        matched_rules: dict[str, float] | None = None,
        disabled_rules: set[str] | None = None,
    ) -> None:
        self.chart = chart
        self.fact_graph = fact_graph
        self.fact_space: dict[str, Any] = fact_space or {}
        self.matched_rules: dict[str, float] = matched_rules or {}
        self.disabled_rules: set[str] = disabled_rules or set()

    # ── Chart access ────────────────────────────────────────

    def get_chart(self) -> BaziChart | None:
        return self.chart

    def set_chart(self, chart: BaziChart) -> None:
        self.chart = chart

    # ── Fact access ─────────────────────────────────────────

    def has_fact(self, name: str) -> bool:
        """Check if a derived fact exists and is truthy."""
        return bool(self.get_fact(name))

    def get_fact(self, name: str, default: Any = None) -> Any:
        """Get a derived fact value.

        Lookup order: FactGraph (by canonical_symbol) → fact_space dict.
        """
        # 1) FactGraph
        if self.fact_graph is not None:
            fact = self.fact_graph.get_by_symbol_and_school(name)
            if fact is not None:
                return fact.value
        # 2) Legacy dict
        return self.fact_space.get(name, default)

    def get_fact_school(self, name: str, school: str, default: Any = None) -> Any:
        """Get a school-specific fact value from FactGraph."""
        if self.fact_graph is not None:
            fact = self.fact_graph.get_by_symbol_and_school(name, school)
            if fact is not None:
                return fact.value
        return default

    # ── Rule tracking ───────────────────────────────────────

    def disable_rule(self, rule_id: str) -> None:
        """Disable a rule (called by meta-rule nodes)."""
        self.disabled_rules.add(rule_id)

    def is_rule_fired(self, rule_id: str) -> bool:
        """Check if a rule has already matched."""
        return rule_id in self.matched_rules

    def record_match(self, rule_id: str, confidence: float = 1.0) -> None:
        """Record a rule match with its confidence."""
        self.matched_rules[rule_id] = confidence

    def get_rule_confidence(self, rule_id: str) -> float:
        """Get the confidence of a previously matched rule."""
        return self.matched_rules.get(rule_id, 0.0)
