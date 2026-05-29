"""
规则数据模型 — CompiledRule & RuleResult
==========================================
Compiled representation of a YAML rule after DSL compilation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from bazi_engine.eval.ast_nodes import ConditionNode


@dataclass
class RuleResult:
    """Rule conclusion: aspects, texts, and structured judgments."""

    aspects: list[str] = field(default_factory=list)
    texts: list[str] = field(default_factory=list)
    judgments: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "aspects": self.aspects,
            "texts": self.texts,
            "judgments": self.judgments,
        }


@dataclass
class CompiledRule:
    """Compiled rule — DSL YAML → RuleCompiler → CompiledRule.

    A rule = AST condition tree + metadata (priority, layer, schools, …).
    """

    rule_id: str = ""
    name: str = ""
    description: str = ""
    conditions: ConditionNode | None = None
    result: RuleResult | None = None

    priority: int = 5
    """Rule priority (1–10). Higher wins during conflict resolution."""

    layer: int = 1
    """Inference layer (0–6). Higher layers can override lower ones."""

    schools: list[str] = field(default_factory=list)
    """School attribution. Empty = consensus (四家共识)."""

    tags: list[str] = field(default_factory=list)
    base_confidence: float = 0.8

    meta_overrides: list[str] = field(default_factory=list)
    """IDs of rules this meta-rule disables."""

    is_blocking: bool = False
    """If True, matching this rule blocks other rules in the same layer."""

    entity_refs: list[str] = field(default_factory=list)
    """Referenced KG entity IDs for trace linking."""

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "name": self.name,
            "description": self.description,
            "layer": self.layer,
            "priority": self.priority,
            "schools": self.schools,
            "tags": self.tags,
            "base_confidence": self.base_confidence,
            "is_blocking": self.is_blocking,
            "meta_overrides": self.meta_overrides,
            "entity_refs": self.entity_refs,
            "result": self.result.to_dict() if self.result else {},
            "conditions": self.conditions.to_dict() if self.conditions else {},
        }
