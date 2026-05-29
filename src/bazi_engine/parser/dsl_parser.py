"""
DSL 解析器 — RuleCompiler & ConditionParser
=============================================
Compile YAML rule dicts into CompiledRule objects with AST condition trees.
"""

from __future__ import annotations

from typing import Any

from bazi_engine.eval.ast_nodes import (
    AndNode,
    ComparisonNode,
    ComparisonOp,
    ConditionNode,
    DerivedFactCheckNode,
    OrNode,
    NotNode,
    RelationNode,
    RuleFiredNode,
    RuleBlockNode,
    StringsMatchNode,
)
from bazi_engine.models.rule import CompiledRule, RuleResult


class RuleCompiler:
    """Compile a YAML rule dict into a CompiledRule."""

    @staticmethod
    def compile(rule_dict: dict[str, Any]) -> CompiledRule:
        """Compile a single YAML rule dict.

        Args:
            rule_dict: Raw YAML rule as loaded from file.

        Returns:
            CompiledRule with parsed AST conditions and result.
        """
        rule_id = rule_dict.get("id", "")
        name = rule_dict.get("name", rule_id)
        description = rule_dict.get("description", "")

        # Compile conditions
        conditions_node: ConditionNode | None = None
        if "conditions" in rule_dict:
            conditions_node = ConditionParser.parse(rule_dict["conditions"])

        # Compile result
        result: RuleResult | None = None
        if "result" in rule_dict:
            r = rule_dict["result"]
            result = RuleResult(
                aspects=r.get("aspects", []),
                texts=r.get("texts", []),
                judgments=r.get("judgments", []),
            )

        return CompiledRule(
            rule_id=rule_id,
            name=name,
            description=description,
            conditions=conditions_node,
            result=result,
            priority=rule_dict.get("priority", 5),
            layer=rule_dict.get("layer", 1),
            schools=rule_dict.get("schools", []),
            tags=rule_dict.get("tags", []),
            base_confidence=rule_dict.get("base_confidence", 0.8),
            meta_overrides=rule_dict.get("meta_overrides", []),
            is_blocking=rule_dict.get("is_blocking", False),
            entity_refs=rule_dict.get("entity_refs", []),
        )


class ConditionParser:
    """Parse a condition block from YAML into an AST ConditionNode tree."""

    @staticmethod
    def parse(condition: dict[str, Any] | list) -> ConditionNode:
        """Parse a condition block.

        Supported top-level keys: ``all``, ``any``, ``not``, ``ten_shen``,
        ``derived_fact``, ``relation``, ``rule_fired``, ``rule_block``,
        ``strings``.
        """
        if isinstance(condition, list):
            # List of conditions → implicit AND
            children = [ConditionParser.parse(c) for c in condition]
            return AndNode(children=children)

        if "all" in condition:
            children = [ConditionParser.parse(c) for c in condition["all"]]
            return AndNode(children=children, label=condition.get("label", "AND"))

        if "any" in condition:
            children = [ConditionParser.parse(c) for c in condition["any"]]
            return OrNode(children=children, label=condition.get("label", "OR"))

        if "not" in condition:
            child = ConditionParser.parse(condition["not"])
            return NotNode(child=child, label=condition.get("label", "NOT"))

        if "ten_shen" in condition:
            ts = condition["ten_shen"]
            # ts can be a dict like {"name": "七杀", "count": {"gte": 1}}
            # or a plain string like "七杀"
            if isinstance(ts, dict):
                symbol = ts.get("name", str(ts))
                op, expected = ComparisonOp.from_dict(ts)
            else:
                symbol = str(ts)
                op, expected = ComparisonOp.from_dict(condition)
            return ComparisonNode(
                symbol_name=symbol,
                op=op,
                expected=expected,
                source="ten_shen",
                label=condition.get("label", f"十神:{symbol}"),
            )

        if "derived_fact" in condition:
            fact_info = condition["derived_fact"]
            # fact_info can be a dict like {"name": "...", "expected": true}
            # or a plain string fact name
            if isinstance(fact_info, dict):
                fact_name = fact_info.get("name", str(fact_info))
                expected = fact_info.get("expected", fact_info.get("eq", True))
            else:
                fact_name = str(fact_info)
                expected = condition.get("eq", condition.get("expected", True))
            return DerivedFactCheckNode(
                fact_name=fact_name,
                expected=expected,
                label=condition.get("label", f"事实:{fact_name}"),
            )

        if "relation" in condition:
            rel = condition["relation"]
            return RelationNode(
                source=rel.get("source", ""),
                relation=rel.get("type", ""),
                target=rel.get("target", ""),
                label=condition.get("label", "RELATION"),
            )

        if "rule_fired" in condition:
            rf = condition["rule_fired"]
            # rf can be a dict like {"rule_id": "...", "decay_factor": 0.9}
            # or a plain string rule_id
            if isinstance(rf, dict):
                rule_id = rf.get("rule_id", rf.get("id", ""))
                decay = rf.get("decay_factor", 0.9)
            else:
                rule_id = str(rf)
                decay = condition.get("decay_factor", 0.9)
            return RuleFiredNode(
                rule_id=rule_id,
                decay_factor=decay,
                label=condition.get("label", "RULE_FIRED"),
            )

        if "rule_block" in condition:
            return RuleBlockNode(
                target_rule_id=condition["rule_block"],
                label=condition.get("label", "RULE_BLOCK"),
            )

        if "strings" in condition:
            return StringsMatchNode(
                keywords=condition["strings"],
                label=condition.get("label", "STRINGS_MATCH"),
            )

        # Fallback: treat as comparison on a symbol
        if "symbol" in condition:
            op, expected = ComparisonOp.from_dict(condition)
            return ComparisonNode(
                symbol_name=condition["symbol"],
                op=op,
                expected=expected,
                source=condition.get("source", "fact"),
                label=condition.get("label", f"符号:{condition['symbol']}"),
            )

        # Empty or unknown condition — always true
        return AndNode(children=[], label="EMPTY")
