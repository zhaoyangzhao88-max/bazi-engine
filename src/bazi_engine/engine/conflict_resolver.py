"""
冲突解析器 — ConflictResolver
===============================
7-strategy arbitration chain for resolving conflicting rule matches:

  MetaBlock → LayerOverride → PatternOverride → ClimateOverride
  → SchoolVote → Specificity → Priority
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

from bazi_engine.constants import AUTHOR_LINEAGE_MAP

if TYPE_CHECKING:
    from bazi_engine.engine.runtime import RuleMatchResult


@dataclass
class Conflict:
    """A conflict: rules with contradictory conclusions on the same aspect."""

    aspect: str
    rule_ids: list[str]
    matches: list[RuleMatchResult] = field(default_factory=list)


@dataclass
class Resolution:
    """Conflict resolution result."""

    winner: str
    eliminated: list[str] = field(default_factory=list)
    strategy: str = ""
    reason: str = ""


class ResolutionStrategy:
    """Base class for resolution strategies."""

    name: str = "base"

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution | None:
        raise NotImplementedError


# ── Strategies ──────────────────────────────────────────────


class MetaBlockStrategy(ResolutionStrategy):
    """Meta-rule blocking: a meta-rule explicitly disables another rule."""

    name = "meta_block"

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution | None:
        matched_ids = set(context.get("matched_ids", set())) if context else set()
        meta_overrides = context.get("meta_overrides", {}) if context else {}
        eliminated = [r for r in conflict.rule_ids if any(
            r in meta_overrides.get(m, []) for m in matched_ids
        )]
        if eliminated:
            winners = [r for r in conflict.rule_ids if r not in eliminated]
            if len(winners) == 1:
                return Resolution(winners[0], eliminated, self.name,
                                  f"meta-block: {eliminated}")
        return None


class LayerOverrideStrategy(ResolutionStrategy):
    """Higher layer wins over lower layer."""

    name = "layer_override"

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution | None:
        layers = context.get("layers", {}) if context else {}
        max_layer = max((layers.get(r, 0) for r in conflict.rule_ids), default=0)
        top = [r for r in conflict.rule_ids if layers.get(r, 0) == max_layer]
        if len(top) == 1:
            eliminated = [r for r in conflict.rule_ids if r != top[0]]
            return Resolution(top[0], eliminated, self.name,
                              f"layer {max_layer} overrides lower")
        return None


class PatternOverrideStrategy(ResolutionStrategy):
    """从格 (special pattern) rules override 正格 (normal pattern) rules."""

    name = "pattern_override"

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution | None:
        tags = context.get("tags", {}) if context else {}
        conggu = [r for r in conflict.rule_ids if "从格" in tags.get(r, [])]
        zhenggu = [r for r in conflict.rule_ids if "格局" in tags.get(r, []) and r not in conggu]
        if conggu and zhenggu:
            return Resolution(conggu[0], zhenggu, self.name,
                              "从格 overrides 正格")
        return None


class ClimateOverrideStrategy(ResolutionStrategy):
    """调候 (climate adjustment) rules override normal rules."""

    name = "climate_override"

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution | None:
        tags = context.get("tags", {}) if context else {}
        climate = [r for r in conflict.rule_ids if "调候" in tags.get(r, [])]
        normal = [r for r in conflict.rule_ids if r not in climate]
        if climate and normal:
            return Resolution(climate[0], normal, self.name, "调候 overrides normal")
        return None


class SchoolVoteStrategy(ResolutionStrategy):
    """More school support wins (using AUTHOR_LINEAGE_MAP)."""

    name = "school_vote"

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution | None:
        schools_map = context.get("schools", {}) if context else {}

        def _vote_count(rule_id: str) -> int:
            rule_schools = schools_map.get(rule_id, [])
            if not rule_schools:
                return 4  # consensus = all 4 schools
            return len(rule_schools)

        counts = {r: _vote_count(r) for r in conflict.rule_ids}
        max_votes = max(counts.values())
        top = [r for r, c in counts.items() if c == max_votes]
        if len(top) == 1:
            eliminated = [r for r in conflict.rule_ids if r != top[0]]
            return Resolution(top[0], eliminated, self.name,
                              f"school vote: {counts[top[0]]} > others")
        return None


class SpecificityStrategy(ResolutionStrategy):
    """More conditions = more specific = wins."""

    name = "specificity"

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution | None:
        cond_counts = context.get("condition_counts", {}) if context else {}
        max_spec = max((cond_counts.get(r, 0) for r in conflict.rule_ids), default=0)
        top = [r for r in conflict.rule_ids if cond_counts.get(r, 0) == max_spec]
        if len(top) == 1:
            eliminated = [r for r in conflict.rule_ids if r != top[0]]
            return Resolution(top[0], eliminated, self.name,
                              f"specificity: {max_spec} conditions")
        return None


class PriorityStrategy(ResolutionStrategy):
    """Higher priority number wins (final fallback)."""

    name = "priority"

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution | None:
        priorities = context.get("priorities", {}) if context else {}
        max_pri = max((priorities.get(r, 0) for r in conflict.rule_ids), default=0)
        top = [r for r in conflict.rule_ids if priorities.get(r, 0) == max_pri]
        if len(top) == 1:
            eliminated = [r for r in conflict.rule_ids if r != top[0]]
            return Resolution(top[0], eliminated, self.name,
                              f"priority: {max_pri}")
        return None


# ── Resolver ────────────────────────────────────────────────

_DEFAULT_STRATEGIES: list[ResolutionStrategy] = [
    MetaBlockStrategy(),
    LayerOverrideStrategy(),
    PatternOverrideStrategy(),
    ClimateOverrideStrategy(),
    SchoolVoteStrategy(),
    SpecificityStrategy(),
    PriorityStrategy(),
]


class ConflictResolver:
    """Resolve conflicts between rule matches using a 7-strategy chain.

    Each strategy tries to resolve; the first with a definitive result wins.
    """

    def __init__(self, strategies: list[ResolutionStrategy] | None = None) -> None:
        self.strategies = strategies or list(_DEFAULT_STRATEGIES)

    def resolve(self, conflict: Conflict, context: dict[str, Any] | None = None) -> Resolution:
        """Resolve a conflict. Falls back to first rule if no strategy decides."""
        for strategy in self.strategies:
            result = strategy.resolve(conflict, context)
            if result is not None:
                return result
        # Fallback: first rule wins
        return Resolution(
            winner=conflict.rule_ids[0],
            eliminated=conflict.rule_ids[1:],
            strategy="fallback",
            reason="no strategy could decide; first rule wins",
        )

    def resolve_all(
        self,
        matches: list[RuleMatchResult],
        context: dict[str, Any] | None = None,
    ) -> list[RuleMatchResult]:
        """Resolve all conflicts in a list of matches.

        Groups matches by aspect, resolves conflicts within each group.
        """
        # Group by aspect
        aspect_groups: dict[str, list[RuleMatchResult]] = {}
        for m in matches:
            for aspect in (m.result.aspects if m.result else ["default"]):
                if aspect not in aspect_groups:
                    aspect_groups[aspect] = []
                aspect_groups[aspect].append(m)

        resolved_ids: set[str] = set()
        eliminated_ids: set[str] = set()
        results: list[RuleMatchResult] = []

        for aspect, group in aspect_groups.items():
            if len(group) <= 1:
                for m in group:
                    if m.rule_id not in eliminated_ids:
                        resolved_ids.add(m.rule_id)
                        results.append(m)
                continue

            rule_ids = [m.rule_id for m in group]
            conflict = Conflict(aspect=aspect, rule_ids=rule_ids, matches=group)
            resolution = self.resolve(conflict, context)
            resolved_ids.add(resolution.winner)
            eliminated_ids.update(resolution.eliminated)

        # Add winners
        for m in matches:
            if m.rule_id in resolved_ids and m.rule_id not in eliminated_ids:
                results.append(m)

        return results
