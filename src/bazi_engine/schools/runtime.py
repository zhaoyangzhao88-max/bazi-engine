"""
SchoolRuntime — Isolated inference runtime for a single school.
===============================================================
Encapsulates a complete inference pipeline:
  compile → evaluate → resolve → result

Each SchoolRuntime owns its own:
  - SchoolCompiler (school-specific fact derivation)
  - FactGraph (isolated, school-only)
  - Filtered rules (only rules applicable to this school)
  - ConflictResolver (school-internal conflict resolution)
  - EvalContext (school-specific evaluation context)
"""

from __future__ import annotations

from typing import Any

from bazi_engine.engine.conflict_resolver import ConflictResolver
from bazi_engine.engine.runtime import RuleMatchResult
from bazi_engine.eval.context import EvalContext
from bazi_engine.facts.fact_graph import FactGraph
from bazi_engine.models.chart import BaziChart
from bazi_engine.models.rule import CompiledRule
from bazi_engine.parser.dsl_parser import RuleCompiler
from bazi_engine.schools.base import SchoolCompiler
from bazi_engine.schools.config import SchoolConfig
from bazi_engine.schools.result import SchoolInferenceResult


class SchoolRuntime:
    """Isolated inference runtime for a single school.

    Usage::

        config = SCHOOL_XU_LEYU
        compiler = XuLeyuCompiler(config)
        rt = SchoolRuntime(config, compiler)
        rt.load_rules(rules_data)
        result = rt.run(chart)
    """

    def __init__(self, config: SchoolConfig, compiler: SchoolCompiler) -> None:
        self.config = config
        self.compiler = compiler
        self._rules: dict[str, CompiledRule] = {}
        self._conflict_resolver = ConflictResolver()
        self._fact_graph: FactGraph | None = None
        self._chart: BaziChart | None = None
        self._raw_matches: list[RuleMatchResult] = []

    @property
    def school_name(self) -> str:
        return self.config.name

    # ── Load ──

    def load_rules(self, all_rules: list[dict]) -> None:
        """Filter and load rules applicable to this school."""
        self._rules.clear()

        for data in all_rules:
            compiled = RuleCompiler.compile(data)
            if self._rule_applies(compiled):
                self._rules[compiled.rule_id] = compiled

    def _rule_applies(self, rule: CompiledRule) -> bool:
        """Check if a rule is applicable to this school."""
        if not rule.schools:
            return True  # Empty = consensus, applies to all schools
        return self.config.display_name in rule.schools

    # ── Run ──

    def run(self, chart: BaziChart) -> SchoolInferenceResult:
        """Execute the full inference pipeline for this school."""
        self._chart = chart
        self._raw_matches.clear()

        # 1. Compile facts into isolated FactGraph
        self._fact_graph = self.compiler.compile(chart)

        # 2. Set up evaluation context with THIS school's FactGraph
        ctx = EvalContext(chart=chart, fact_graph=self._fact_graph)

        # 3. Build layer order
        layer_order = self._build_layer_order()

        # 4. Evaluate rules by layer
        for layer_ids in layer_order:
            for rule_id in layer_ids:
                if rule_id in ctx.disabled_rules:
                    continue
                rule = self._rules.get(rule_id)
                if not rule or not rule.conditions:
                    continue

                eval_result = rule.conditions.evaluate(ctx)
                if eval_result.matched:
                    match = RuleMatchResult(
                        rule_id=rule_id,
                        rule_name=rule.name,
                        layer=rule.layer,
                        priority=rule.priority,
                        confidence=rule.base_confidence * eval_result.confidence,
                        evidence=eval_result.evidence,
                        matched=True,
                        schools=rule.schools,
                        tags=rule.tags,
                        result=rule.result,
                        meta_overrides=rule.meta_overrides,
                        is_blocking=rule.is_blocking,
                        condition_count=self._count_conditions(rule.conditions),
                        eval_detail=eval_result,
                    )
                    self._raw_matches.append(match)
                    ctx.record_match(rule_id, match.confidence)

                    # Apply meta-overrides (disable blocked rules)
                    if rule.meta_overrides:
                        for blocked_id in rule.meta_overrides:
                            ctx.disable_rule(blocked_id)

        # 5. Resolve conflicts (school-internal only)
        context = self._build_context()
        resolved = self._conflict_resolver.resolve_all(self._raw_matches, context)

        # 6. Extract conclusions
        body_strength = self._extract_fact_value("身旺")
        pattern_type_val = self._extract_fact_value("格局评估")
        body_strength_level = self._extract_fact_value("身强弱等级")
        climate_needed_raw = self._extract_fact_value("需调候")

        return SchoolInferenceResult(
            school_name=self.config.name,
            school_display=self.config.display_name,
            fact_graph=self._fact_graph,
            raw_matches=list(self._raw_matches),
            resolved_matches=resolved,
            body_strength=body_strength,
            pattern_type=pattern_type_val,
            body_strength_level=body_strength_level,
            climate_needed=bool(climate_needed_raw),
            matched_count=len(self._raw_matches),
            resolved_count=len(resolved),
        )

    # ── Helpers ──

    def _build_layer_order(self) -> list[list[str]]:
        """Build layer order from loaded rules."""
        layers: dict[int, list[str]] = {}
        for rule_id, rule in self._rules.items():
            if rule.layer not in layers:
                layers[rule.layer] = []
            layers[rule.layer].append(rule_id)
        return [layers[k] for k in sorted(layers)]

    def _build_context(self) -> dict[str, Any]:
        """Build the context dict for conflict resolution."""
        return {
            "layers": {r.rule_id: r.layer for r in self._raw_matches},
            "priorities": {r.rule_id: r.priority for r in self._raw_matches},
            "tags": {r.rule_id: r.tags for r in self._raw_matches},
            "schools": {r.rule_id: r.schools for r in self._raw_matches},
            "condition_counts": {r.rule_id: r.condition_count for r in self._raw_matches},
            "matched_ids": {r.rule_id for r in self._raw_matches},
            "meta_overrides": {r.rule_id: r.meta_overrides for r in self._raw_matches},
        }

    @staticmethod
    def _count_conditions(node: Any) -> int:
        """Count the number of condition nodes in an AST tree."""
        if node is None:
            return 0
        if hasattr(node, "children") and node.children:
            return 1 + sum(SchoolRuntime._count_conditions(c) for c in node.children)
        if hasattr(node, "child") and node.child:
            return 1 + SchoolRuntime._count_conditions(node.child)
        return 1

    def _extract_fact_value(self, symbol: str) -> str:
        """Extract a fact value from the school's FactGraph."""
        if not self._fact_graph:
            return ""
        fact = self._fact_graph.get_by_symbol_and_school(symbol, self.config.display_name)
        if fact:
            return str(fact.value) if fact.value is not None else ""
        return ""
