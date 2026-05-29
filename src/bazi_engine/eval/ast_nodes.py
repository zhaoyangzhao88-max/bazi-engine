"""
AST 节点体系 — 规则条件表达式
================================
Each condition type = a ConditionNode subclass.
Each node implements ``evaluate(ctx) → EvalResult``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable

from bazi_engine.models.eval_result import EvalResult


# ── Comparison operators ────────────────────────────────────

_COMPARE_FNS: dict[str, Callable[[Any, Any], bool]] = {
    "==": lambda a, e: a == e,
    "!=": lambda a, e: a != e,
    ">": lambda a, e: a > e,
    ">=": lambda a, e: a >= e,
    "<": lambda a, e: a < e,
    "<=": lambda a, e: a <= e,
    "exists": lambda a, e: bool(a),
}


class ComparisonOp:
    """Comparison operator wrapper."""

    def __init__(self, symbol: str, compare_fn: Callable[[Any, Any], bool] | None = None) -> None:
        self.symbol = symbol
        self._compare = compare_fn or _COMPARE_FNS.get(symbol, lambda a, e: a == e)

    def compare(self, actual: Any, expected: Any) -> bool:
        return self._compare(actual, expected)

    def to_dict(self) -> dict:
        return {"symbol": self.symbol}

    @classmethod
    def from_dict(cls, d: dict) -> tuple[ComparisonOp, Any]:
        """Infer operator and expected value from a DSL condition dict."""
        if "eq" in d:
            return cls("=="), d["eq"]
        if "ne" in d:
            return cls("!="), d["ne"]
        if "gt" in d:
            return cls(">"), d["gt"]
        if "gte" in d:
            return cls(">="), d["gte"]
        if "lt" in d:
            return cls("<"), d["lt"]
        if "lte" in d:
            return cls("<="), d["lte"]
        if "exists" in d:
            return cls("exists"), d.get("exists", True)
        count = d.get("count", {})
        for key in ("eq", "ne", "gt", "gte", "lt", "lte", "exists"):
            if key in count:
                return cls.from_dict({key: count[key]})
        return cls("=="), 1

    @classmethod
    def from_serialized(cls, d: dict) -> ComparisonOp:
        return cls(symbol=d.get("symbol", "=="))


# ── Abstract base ───────────────────────────────────────────


class ConditionNode(ABC):
    """AST node abstract base class."""

    label: str = ""

    @abstractmethod
    def evaluate(self, ctx: Any) -> EvalResult:
        """Evaluate this node against an EvalContext."""
        ...

    def to_dict(self) -> dict:
        return {"type": self.__class__.__name__}

    @classmethod
    def from_dict(cls, d: dict) -> ConditionNode:
        """Deserialize from dict."""
        node_type = d.get("type", "")
        if node_type == "AndNode":
            return AndNode(
                children=[ConditionNode.from_dict(c) for c in d.get("children", [])],
                label=d.get("label", "AND"),
            )
        if node_type == "OrNode":
            return OrNode(
                children=[ConditionNode.from_dict(c) for c in d.get("children", [])],
                label=d.get("label", "OR"),
            )
        if node_type == "NotNode":
            child = ConditionNode.from_dict(d["child"]) if d.get("child") else None
            return NotNode(child=child, label=d.get("label", "NOT"))  # type: ignore[arg-type]
        if node_type == "ComparisonNode":
            op = ComparisonOp.from_serialized(d.get("op", {}))
            return ComparisonNode(
                symbol_name=d.get("symbol_name", ""),
                op=op,
                expected=d.get("expected"),
                source=d.get("source", "ten_shen"),
                label=d.get("label", "COMPARE"),
            )
        if node_type == "RelationNode":
            return RelationNode(
                source=d.get("source", ""),
                relation=d.get("relation", ""),
                target=d.get("target", ""),
                label=d.get("label", "RELATION"),
            )
        if node_type == "DerivedFactCheckNode":
            return DerivedFactCheckNode(
                fact_name=d.get("fact_name", ""),
                expected=d.get("expected", True),
                label=d.get("label", "FACT_CHECK"),
            )
        if node_type == "RuleFiredNode":
            return RuleFiredNode(
                rule_id=d.get("rule_id", ""),
                decay_factor=d.get("decay_factor", 0.9),
                label=d.get("label", "RULE_FIRED"),
            )
        if node_type == "RuleBlockNode":
            return RuleBlockNode(
                target_rule_id=d.get("target_rule_id", ""),
                label=d.get("label", "RULE_BLOCK"),
            )
        if node_type == "StringsMatchNode":
            return StringsMatchNode(
                keywords=d.get("keywords", []),
                label=d.get("label", "STRINGS_MATCH"),
            )
        raise ValueError(f"Unknown AST node type: {node_type}")

    def and_(self, other: ConditionNode) -> AndNode:
        return AndNode([self, other])

    def or_(self, other: ConditionNode) -> OrNode:
        return OrNode([self, other])

    def __invert__(self) -> NotNode:
        return NotNode(self)


# ── Logic nodes ─────────────────────────────────────────────


@dataclass
class AndNode(ConditionNode):
    """ALL: all children must match. Confidence = min of children."""

    children: list[ConditionNode] = field(default_factory=list)
    label: str = "AND"

    def to_dict(self) -> dict:
        return {
            "type": "AndNode",
            "label": self.label,
            "children": [c.to_dict() for c in self.children],
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        children_results: dict[str, EvalResult] = {}
        all_matched = True
        min_conf = 1.0
        all_evidence: list[str] = []

        for i, child in enumerate(self.children):
            result = child.evaluate(ctx)
            key = child.label if child.label else f"child_{i}"
            children_results[key] = result
            if not result.matched:
                all_matched = False
            min_conf = min(min_conf, result.confidence)
            all_evidence.extend(result.evidence)

        return EvalResult(
            matched=all_matched,
            confidence=min_conf if all_matched else 0.0,
            evidence=[f"AND({len(self.children)} conditions)"] + all_evidence,
            children=children_results,
        )


@dataclass
class OrNode(ConditionNode):
    """ANY: at least one child matches. Confidence = max of matched children."""

    children: list[ConditionNode] = field(default_factory=list)
    label: str = "OR"

    def to_dict(self) -> dict:
        return {
            "type": "OrNode",
            "label": self.label,
            "children": [c.to_dict() for c in self.children],
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        children_results: dict[str, EvalResult] = {}
        matched_any = False
        best_conf = 0.0
        all_evidence: list[str] = []

        for i, child in enumerate(self.children):
            result = child.evaluate(ctx)
            key = child.label if child.label else f"child_{i}"
            children_results[key] = result
            if result.matched:
                matched_any = True
                best_conf = max(best_conf, result.confidence)
            all_evidence.extend(result.evidence)

        return EvalResult(
            matched=matched_any,
            confidence=best_conf if matched_any else 0.0,
            evidence=[f"OR({len(self.children)} conditions)"] + all_evidence,
            children=children_results,
        )


@dataclass
class NotNode(ConditionNode):
    """NOT: child must not match. Confidence = 1 - child.confidence."""

    child: ConditionNode = None  # type: ignore[assignment]
    label: str = "NOT"

    def to_dict(self) -> dict:
        return {
            "type": "NotNode",
            "label": self.label,
            "child": self.child.to_dict() if self.child else None,
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        result = self.child.evaluate(ctx)
        return EvalResult(
            matched=not result.matched,
            confidence=1.0 - result.confidence if not result.matched else 0.0,
            evidence=[f"NOT({result.evidence})"] if result.evidence else ["NOT"],
            children={"not": result},
        )


# ── Leaf nodes ──────────────────────────────────────────────


@dataclass
class ComparisonNode(ConditionNode):
    """Compare a symbol value against an expected value.

    Sources: ``ten_shen`` (ten-god count), ``fact`` (derived fact), ``element`` (five-element count).
    """

    symbol_name: str = ""
    op: ComparisonOp = None  # type: ignore[assignment]
    expected: Any = None
    source: str = "ten_shen"
    label: str = "COMPARE"

    def to_dict(self) -> dict:
        return {
            "type": "ComparisonNode",
            "label": self.label,
            "symbol_name": self.symbol_name,
            "op": self.op.to_dict() if self.op else {},
            "expected": self.expected,
            "source": self.source,
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        actual, trace, fact_id = self._resolve_value(ctx)
        if actual is None:
            return EvalResult(
                matched=False,
                confidence=0.0,
                evidence=[f"{self.symbol_name}: not found in chart"],
            )

        matched = self.op.compare(actual, self.expected)
        confidence = 1.0
        if matched and isinstance(actual, (int, float)) and isinstance(self.expected, (int, float)):
            if self.expected > 0:
                ratio = actual / self.expected
                confidence = min(1.0, 0.7 + ratio * 0.05) if ratio >= 1.0 else max(0.5, ratio + 0.3)
            elif actual == self.expected:
                confidence = 1.0
        if not matched:
            confidence = 0.0

        op_sym = getattr(self.op, "symbol", "?")
        mark = "[OK]" if matched else "[FAIL]"
        return EvalResult(
            matched=matched,
            confidence=confidence,
            evidence=[f"{self.symbol_name}={actual} {op_sym} {self.expected} {mark}"] + trace,
            resolved_facts=[fact_id] if fact_id else [],
        )

    def _resolve_value(self, ctx: Any) -> tuple[Any, list[str], str]:
        """Resolve the current value of the symbol from the context."""
        trace: list[str] = []
        fact_id = ""

        # 1) FactGraph lookup
        if hasattr(ctx, "fact_graph") and ctx.fact_graph is not None:
            fact = ctx.fact_graph.get_by_symbol_and_school(self.symbol_name)
            if fact is not None:
                trace.append(f"{self.symbol_name}(FactGraph)={fact.value}")
                return fact.value, trace, fact.id

        # 2) Fact space (legacy dict)
        if hasattr(ctx, "fact_space") and ctx.fact_space and self.symbol_name in ctx.fact_space:
            val = ctx.fact_space[self.symbol_name]
            trace.append(f"{self.symbol_name}(fact)={val}")
            return val, trace, self.symbol_name

        # 3) Chart ten-god count
        if hasattr(ctx, "chart") and ctx.chart and hasattr(ctx.chart, "ten_god_count"):
            val = ctx.chart.ten_god_count(self.symbol_name)
            trace.append(f"{self.symbol_name}(ten_god)={val}")
            return val, trace, fact_id

        return None, trace, fact_id


@dataclass
class RelationNode(ConditionNode):
    """Check a 生克 relationship between two entities."""

    source: str = ""
    relation: str = ""
    target: str = ""
    label: str = "RELATION"

    def to_dict(self) -> dict:
        return {
            "type": "RelationNode",
            "label": self.label,
            "source": self.source,
            "relation": self.relation,
            "target": self.target,
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        from bazi_engine.constants import STEM_ELEMENT, BRANCH_ELEMENT, WUXING_SHENG, WUXING_KE, BRANCH_CHONG

        elem_map = {**STEM_ELEMENT, **BRANCH_ELEMENT}
        src_elem = elem_map.get(self.source, "")
        tgt_elem = elem_map.get(self.target, "")

        if not src_elem or not tgt_elem:
            return EvalResult(matched=False, confidence=0.0,
                              evidence=[f"{self.source} or {self.target}: unknown element"])

        matched = False
        if self.relation == "生":
            matched = WUXING_SHENG.get(src_elem) == tgt_elem
        elif self.relation == "克":
            matched = WUXING_KE.get(src_elem) == tgt_elem
        elif self.relation == "冲":
            matched = BRANCH_CHONG.get(self.source) == self.target

        evidence = [f"{self.source}({src_elem}) {self.relation} {self.target}({tgt_elem}) → {'[OK]' if matched else '[FAIL]'}"]
        return EvalResult(
            matched=matched,
            confidence=0.8 if matched else 0.0,
            evidence=evidence,
        )


@dataclass
class DerivedFactCheckNode(ConditionNode):
    """Check a derived fact against an expected value."""

    fact_name: str = ""
    expected: bool = True
    label: str = "FACT_CHECK"

    def to_dict(self) -> dict:
        return {
            "type": "DerivedFactCheckNode",
            "label": self.label,
            "fact_name": self.fact_name,
            "expected": self.expected,
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        fact_id = ""
        actual = ctx.get_fact(self.fact_name)
        if actual is None:
            actual = False
        else:
            if hasattr(ctx, "fact_graph") and ctx.fact_graph is not None:
                f = ctx.fact_graph.get_by_symbol_and_school(self.fact_name)
                if f is not None:
                    fact_id = f.id
        matched = bool(actual) == self.expected
        mark = "[OK]" if matched else "[FAIL]"
        return EvalResult(
            matched=matched,
            confidence=0.85 if matched else 0.0,
            evidence=[f"fact[{self.fact_name}]={actual} (expected {self.expected}) {mark}"],
            resolved_facts=[fact_id] if fact_id else [],
        )


# ── Meta-rule nodes ─────────────────────────────────────────


@dataclass
class RuleFiredNode(ConditionNode):
    """Check whether another rule has already fired in this inference run."""

    rule_id: str = ""
    decay_factor: float = 0.9
    label: str = "RULE_FIRED"

    def to_dict(self) -> dict:
        return {
            "type": "RuleFiredNode",
            "label": self.label,
            "rule_id": self.rule_id,
            "decay_factor": self.decay_factor,
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        fired = ctx.is_rule_fired(self.rule_id)
        base_conf = ctx.get_rule_confidence(self.rule_id)
        propagated = base_conf * self.decay_factor if fired else 0.0
        return EvalResult(
            matched=fired,
            confidence=propagated,
            evidence=[f"rule[{self.rule_id}] {'fired' if fired else 'not fired'} (conf={base_conf:.2f}→{propagated:.2f})"],
        )


@dataclass
class RuleBlockNode(ConditionNode):
    """Disable another rule in the current context (meta-rule)."""

    target_rule_id: str = ""
    label: str = "RULE_BLOCK"

    def to_dict(self) -> dict:
        return {
            "type": "RuleBlockNode",
            "label": self.label,
            "target_rule_id": self.target_rule_id,
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        ctx.disable_rule(self.target_rule_id)
        return EvalResult(
            matched=True,
            confidence=1.0,
            evidence=[f"disabled rule: {self.target_rule_id}"],
        )


@dataclass
class StringsMatchNode(ConditionNode):
    """Text keyword match — auto-extracted rules always match with low confidence."""

    keywords: list[str] = field(default_factory=list)
    label: str = "STRINGS_MATCH"

    def to_dict(self) -> dict:
        return {
            "type": "StringsMatchNode",
            "label": self.label,
            "keywords": self.keywords,
        }

    def evaluate(self, ctx: Any) -> EvalResult:
        return EvalResult(
            matched=True,
            confidence=0.45,
            evidence=[f"text keywords (auto-extracted): {', '.join(self.keywords)} — cannot auto-validate"],
        )
