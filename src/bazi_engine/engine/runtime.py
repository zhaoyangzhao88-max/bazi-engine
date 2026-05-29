"""
推理运行时 — InferenceRuntime
===============================
Core state machine managing the inference lifecycle:

  IDLE → LOADED → DERIVED → MATCHED → RESOLVED → SYNTHESIZED → OUTPUT
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any

from bazi_engine.engine.conflict_resolver import ConflictResolver
from bazi_engine.eval.context import EvalContext
from bazi_engine.facts.fact_compiler import FactCompiler
from bazi_engine.models.chart import BaziChart
from bazi_engine.models.eval_result import EvalResult
from bazi_engine.models.rule import CompiledRule, RuleResult
from bazi_engine.parser.dsl_parser import RuleCompiler
from bazi_engine.rules.loader import load_rules_from_dir


# ── State machine ───────────────────────────────────────────


class InferenceState(Enum):
    IDLE = auto()
    LOADED = auto()
    DERIVED = auto()
    MATCHED = auto()
    RESOLVED = auto()
    SYNTHESIZED = auto()
    ERROR = auto()


# ── Match result ────────────────────────────────────────────


@dataclass
class RuleMatchResult:
    """Result of a single rule evaluation."""

    rule_id: str = ""
    rule_name: str = ""
    layer: int = 0
    priority: int = 5
    confidence: float = 0.0
    evidence: list[str] = field(default_factory=list)
    matched: bool = False
    schools: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    result: RuleResult | None = None
    meta_overrides: list[str] = field(default_factory=list)
    is_blocking: bool = False
    condition_count: int = 0
    eval_detail: EvalResult | None = None

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "layer": self.layer,
            "confidence": round(self.confidence, 4),
            "matched": self.matched,
            "schools": self.schools,
            "tags": self.tags,
            "result": self.result.to_dict() if self.result else {},
        }


# ── Inference result ────────────────────────────────────────


@dataclass
class InferenceResult:
    """Final inference output."""

    results: list[RuleMatchResult] = field(default_factory=list)
    fact_graph: Any | None = None
    summary: str = ""
    matched_count: int = 0
    resolved_count: int = 0

    def to_text(self) -> str:
        lines = ["=" * 55, "  Inference Results", "=" * 55]
        lines.append(f"\nMatched: {self.matched_count}")
        lines.append(f"Resolved: {self.resolved_count}")
        if not self.results:
            lines.append("\nNo rules matched.")
            return "\n".join(lines)
        lines.append("\n--- Conclusions ---")
        for i, r in enumerate(self.results, 1):
            schools = "四家共识" if not r.schools else "/".join(r.schools)
            lines.append(f"\n  {i}. {r.rule_name} ({schools}, conf: {r.confidence:.2f})")
            if r.evidence:
                for e in r.evidence[:3]:
                    lines.append(f"     [OK] {e}")
            if r.result and r.result.texts:
                for t in r.result.texts[:2]:
                    lines.append(f"     → {t}")
        return "\n".join(lines)


# ── Runtime ─────────────────────────────────────────────────


class InferenceRuntime:
    """Inference runtime state machine.

    Usage::

        rt = InferenceRuntime()
        rt.load_rules(rules_data)
        result = rt.run(chart)
    """

    def __init__(self) -> None:
        self.state = InferenceState.IDLE
        self.fact_compiler = FactCompiler()
        self.conflict_resolver = ConflictResolver()

        # Rules
        self.rules_compiled: dict[str, CompiledRule] = {}
        self.layer_order: list[list[str]] = []

        # State
        self.chart: BaziChart | None = None
        self.ctx: EvalContext | None = None
        self.fact_graph: Any | None = None
        self.raw_matches: list[RuleMatchResult] = []
        self.resolved_matches: list[RuleMatchResult] = []

    # ── Loading ─────────────────────────────────────────────

    def load_rules(self, rules_data: list[dict]) -> None:
        """Load and compile YAML rule dicts."""
        self.rules_compiled.clear()
        for data in rules_data:
            compiled = RuleCompiler.compile(data)
            self.rules_compiled[compiled.rule_id] = compiled

        # Build layer order via topological sort
        layers: dict[int, list[str]] = {}
        for rule_id, rule in self.rules_compiled.items():
            if rule.layer not in layers:
                layers[rule.layer] = []
            layers[rule.layer].append(rule_id)
        self.layer_order = [layers[k] for k in sorted(layers)]
        self.state = InferenceState.LOADED

    def load_rules_from_dir(self, rules_dir: str) -> None:
        """Load rules from a directory of YAML files."""
        rules_data = load_rules_from_dir(rules_dir)
        self.load_rules(rules_data)

    # ── Main inference ──────────────────────────────────────

    def run(self, chart: BaziChart | None = None) -> InferenceResult:
        """Run the full inference pipeline.

        Steps: compile facts → evaluate rules → resolve conflicts → synthesize.
        """
        if chart is not None:
            self.chart = chart

        if self.chart is None:
            raise ValueError("No chart set. Call run(chart) or set_chart() first.")

        try:
            # Stage 1: Compile facts
            self._compile_facts()
            self.state = InferenceState.DERIVED

            # Stage 2: Evaluate rules
            self._evaluate()
            self.state = InferenceState.MATCHED

            # Stage 3: Resolve conflicts
            self._resolve()
            self.state = InferenceState.RESOLVED

            # Stage 4: Synthesize
            result = self._synthesize()
            self.state = InferenceState.SYNTHESIZED
            return result

        except Exception as e:
            self.state = InferenceState.ERROR
            raise

    def run_multi_school(self, chart: BaziChart | None = None) -> dict[str, InferenceResult]:
        """Run inference per school and return results keyed by school name.

        Creates isolated FactGraph + EvalContext per school.
        """
        from bazi_engine.constants import ALL_SCHOOLS

        if chart is not None:
            self.chart = chart
        if self.chart is None:
            raise ValueError("No chart set.")

        results: dict[str, InferenceResult] = {}
        for school in ALL_SCHOOLS:
            # Isolated compilation per school
            fc = FactCompiler()
            fg = fc.compile(self.chart, schools=[school])
            ctx = EvalContext(chart=self.chart, fact_graph=fg)

            matches: list[RuleMatchResult] = []
            for layer_ids in self.layer_order:
                for rule_id in layer_ids:
                    rule = self.rules_compiled.get(rule_id)
                    if not rule or not rule.conditions:
                        continue
                    if rule_id in ctx.disabled_rules:
                        continue
                    eval_result = rule.conditions.evaluate(ctx)
                    if eval_result.matched:
                        ctx.record_match(rule_id, eval_result.confidence)
                        matches.append(RuleMatchResult(
                            rule_id=rule_id,
                            rule_name=rule.name,
                            layer=rule.layer,
                            priority=rule.priority,
                            confidence=eval_result.confidence * rule.base_confidence,
                            evidence=eval_result.evidence,
                            matched=True,
                            schools=rule.schools or [school],
                            tags=rule.tags,
                            result=rule.result,
                            condition_count=len(eval_result.evidence),
                        ))

            resolved = self.conflict_resolver.resolve_all(matches, self._build_context())
            results[school] = InferenceResult(
                results=resolved,
                fact_graph=fg,
                matched_count=len(matches),
                resolved_count=len(resolved),
                summary=f"{school}: {len(resolved)} conclusions",
            )

        return results

    # ── Internal stages ─────────────────────────────────────

    def _compile_facts(self) -> None:
        assert self.chart is not None
        self.fact_graph = self.fact_compiler.compile(self.chart)
        self.ctx = EvalContext(chart=self.chart, fact_graph=self.fact_graph)

    def _evaluate(self) -> None:
        assert self.ctx is not None
        self.raw_matches.clear()

        for layer_ids in self.layer_order:
            for rule_id in layer_ids:
                rule = self.rules_compiled.get(rule_id)
                if not rule or not rule.conditions:
                    continue
                if rule_id in self.ctx.disabled_rules:
                    continue

                eval_result = rule.conditions.evaluate(self.ctx)
                if eval_result.matched:
                    self.ctx.record_match(rule_id, eval_result.confidence)
                    self.raw_matches.append(RuleMatchResult(
                        rule_id=rule_id,
                        rule_name=rule.name,
                        layer=rule.layer,
                        priority=rule.priority,
                        confidence=eval_result.confidence * rule.base_confidence,
                        evidence=eval_result.evidence,
                        matched=True,
                        schools=rule.schools,
                        tags=rule.tags,
                        result=rule.result,
                        meta_overrides=rule.meta_overrides,
                        is_blocking=rule.is_blocking,
                        condition_count=len(eval_result.evidence),
                        eval_detail=eval_result,
                    ))

                    # Apply meta-rule blocking
                    for blocked_id in rule.meta_overrides:
                        self.ctx.disable_rule(blocked_id)

    def _resolve(self) -> None:
        context = self._build_context()
        self.resolved_matches = self.conflict_resolver.resolve_all(
            self.raw_matches, context
        )

    def _synthesize(self) -> InferenceResult:
        return InferenceResult(
            results=self.resolved_matches,
            fact_graph=self.fact_graph,
            matched_count=len(self.raw_matches),
            resolved_count=len(self.resolved_matches),
            summary=f"{len(self.resolved_matches)} conclusions from {len(self.raw_matches)} matches",
        )

    def _build_context(self) -> dict[str, Any]:
        """Build the context dict for conflict resolution."""
        return {
            "layers": {r.rule_id: r.layer for r in self.raw_matches},
            "priorities": {r.rule_id: r.priority for r in self.raw_matches},
            "tags": {r.rule_id: r.tags for r in self.raw_matches},
            "schools": {r.rule_id: r.schools for r in self.raw_matches},
            "condition_counts": {r.rule_id: r.condition_count for r in self.raw_matches},
            "matched_ids": {r.rule_id for r in self.raw_matches},
            "meta_overrides": {r.rule_id: r.meta_overrides for r in self.raw_matches},
        }
