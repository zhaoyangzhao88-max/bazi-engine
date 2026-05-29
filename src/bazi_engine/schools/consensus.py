"""
ConsensusEngine — Integrates multiple SchoolInferenceResults into consensus.
=============================================================================
Three strategies (chain-based, first resolving wins):
  1. MetaConsensus  — meta_rules define priority (调候优先, 格局优先)
  2. WeightedVote   — weighted majority vote (by SchoolConfig.consensus_weight)
  3. MajorityVote   — simple majority count (fallback)

Simplified for the clean rewrite — no ontology/semantic matcher support.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from bazi_engine.schools.config import SCHOOL_REGISTRY, SchoolConfig
from bazi_engine.schools.result import SchoolInferenceResult


# ── Models ──────────────────────────────────────────────────


@dataclass
class SchoolConclusion:
    """A single school's conclusion on one assessment aspect."""

    school_name: str = ""  # "xu_leyu"
    school_display: str = ""  # "徐乐吾"
    aspect: str = ""  # "身旺", "格局", "用神"
    value: str = ""  # The conclusion value
    confidence: float = 0.0
    supporting_rules: list[str] = field(default_factory=list)
    explanation: str = ""

    def to_dict(self) -> dict:
        return {
            "school_name": self.school_name,
            "school_display": self.school_display,
            "aspect": self.aspect,
            "value": self.value,
            "confidence": self.confidence,
            "supporting_rules": self.supporting_rules,
            "explanation": self.explanation,
        }


@dataclass
class ConsensusResult:
    """Aggregated cross-school consensus result."""

    school_results: dict[str, SchoolInferenceResult] = field(default_factory=dict)

    aspects: dict[str, str] = field(default_factory=dict)
    # "身旺" → "身旺" (consensus value, or "分歧" if split)

    conclusions: dict[str, list[SchoolConclusion]] = field(default_factory=dict)
    # "身旺" → [SchoolConclusion(xu_leyu, "身旺", 0.75), ...]

    votes: dict[str, dict[str, int]] = field(default_factory=dict)
    # "身旺" → {"身旺": 3, "身弱": 1}

    agreement: dict[str, str] = field(default_factory=dict)
    # "身旺" → "三家一致" | "四家一致" | "两两分歧" | "无共识"

    resolution_strategy: str = ""
    resolution_reason: str = ""
    strategies_used: list[str] = field(default_factory=list)

    def get_agreement_class(self, aspect: str) -> str:
        """Get CSS-friendly agreement class for the given aspect."""
        ag = self.agreement.get(aspect, "")
        if "四家一致" in ag:
            return "consensus-full"
        elif "三家一致" in ag:
            return "consensus-majority"
        elif "两两分歧" in ag:
            return "consensus-split"
        return "consensus-none"

    def to_dict(self) -> dict:
        return {
            "aspects": self.aspects,
            "conclusions": {
                aspect: [c.to_dict() for c in conclusions]
                for aspect, conclusions in self.conclusions.items()
            },
            "votes": self.votes,
            "agreement": self.agreement,
            "resolution_strategy": self.resolution_strategy,
            "resolution_reason": self.resolution_reason,
            "strategies_used": self.strategies_used,
            "schools": {
                name: result.to_dict() for name, result in self.school_results.items()
            },
        }

    def to_text(self) -> str:
        lines = ["═══ 多学派共识结果 ═══", ""]

        for aspect, value in self.aspects.items():
            ag = self.agreement.get(aspect, "")
            lines.append(f"【{aspect}】→ {value} ({ag})")

            if aspect in self.votes:
                votes = self.votes[aspect]
                lines.append(f"  投票: {votes}")

            if aspect in self.conclusions:
                for c in self.conclusions[aspect]:
                    lines.append(
                        f"  [{c.school_display}] {c.value} "
                        f"(置信度: {c.confidence:.2f})"
                    )
                    if c.explanation:
                        lines.append(f"    {c.explanation}")
            lines.append("")

        if self.resolution_strategy:
            lines.append(f"策略: {self.resolution_strategy}")
            lines.append(f"理由: {self.resolution_reason}")

        return "\n".join(lines)


# ── Strategy enum ───────────────────────────────────────────


class ConsensusStrategy(Enum):
    MAJORITY_VOTE = "majority_vote"
    WEIGHTED_VOTE = "weighted_vote"
    META_CONSENSUS = "meta_consensus"


# ── Engine ──────────────────────────────────────────────────


class ConsensusEngine:
    """Integrates multiple SchoolRuntime outputs into a single ConsensusResult.

    Strategies are applied in priority order. The first strategy that produces
    a clear winner for a given aspect is used. If no strategy produces a winner,
    the aspect is marked as "分歧" (disagreement).
    """

    def __init__(
        self,
        strategies: list[ConsensusStrategy] | None = None,
    ) -> None:
        self.strategies = strategies or [
            ConsensusStrategy.META_CONSENSUS,
            ConsensusStrategy.WEIGHTED_VOTE,
            ConsensusStrategy.MAJORITY_VOTE,
        ]

    def consensus(
        self, school_results: dict[str, SchoolInferenceResult]
    ) -> ConsensusResult:
        """Compute consensus across school results."""
        # Collect per-school configs
        school_configs: dict[str, SchoolConfig] = {}
        for name in school_results:
            if name in SCHOOL_REGISTRY:
                school_configs[name] = SCHOOL_REGISTRY[name]

        # Determine aspects to compare
        aspects = self._collect_aspects(school_results)

        result = ConsensusResult(school_results=school_results)
        result.strategies_used = [s.value for s in self.strategies]

        for aspect in aspects:
            conclusions = self._build_conclusions(aspect, school_results, school_configs)
            result.conclusions[aspect] = conclusions
            result.votes[aspect] = self._count_votes(conclusions)
            result.agreement[aspect] = self._compute_agreement(conclusions)

            # Try strategies in order
            consensus_value = None
            strategy_used = ""

            for strategy in self.strategies:
                if strategy == ConsensusStrategy.META_CONSENSUS:
                    consensus_value = self._meta_consensus(aspect, conclusions, school_configs)
                elif strategy == ConsensusStrategy.WEIGHTED_VOTE:
                    consensus_value = self._weighted_vote(conclusions, school_configs)
                elif strategy == ConsensusStrategy.MAJORITY_VOTE:
                    consensus_value = self._majority_vote(conclusions)

                if consensus_value:
                    strategy_used = strategy.value
                    break

            if consensus_value:
                result.aspects[aspect] = consensus_value
                result.resolution_strategy = strategy_used or result.resolution_strategy
            else:
                result.aspects[aspect] = "分歧"

        return result

    # ── Aspects ──

    def _collect_aspects(
        self, school_results: dict[str, SchoolInferenceResult]
    ) -> list[str]:
        """Determine which aspects to compare across schools."""
        aspects: list[str] = []
        for sr in school_results.values():
            if sr.body_strength:
                aspects.append("身旺")
                break
        for sr in school_results.values():
            if sr.pattern_type:
                aspects.append("格局")
                break
        for sr in school_results.values():
            if hasattr(sr, "climate_needed"):
                aspects.append("调候")
                break
        return aspects

    def _build_conclusions(
        self,
        aspect: str,
        school_results: dict[str, SchoolInferenceResult],
        configs: dict[str, SchoolConfig],
    ) -> list[SchoolConclusion]:
        """Build SchoolConclusion objects for each school on a given aspect."""
        conclusions: list[SchoolConclusion] = []
        for name, sr in school_results.items():
            value: str | None = None
            explanation = ""

            if aspect == "身旺":
                value = sr.body_strength
                level = sr.body_strength_level
                explanation = f"得分等级: {level}" if level else ""
            elif aspect == "格局":
                value = sr.pattern_type
                explanation = ""
            elif aspect == "调候":
                value = "需调候" if sr.climate_needed else "不需调候"
                explanation = ""

            if value:
                display = configs.get(name)
                conclusions.append(
                    SchoolConclusion(
                        school_name=name,
                        school_display=display.display_name if display else name,
                        aspect=aspect,
                        value=value,
                        confidence=0.75,
                        explanation=explanation,
                    )
                )
        return conclusions

    # ── Strategies ──

    def _majority_vote(self, conclusions: list[SchoolConclusion]) -> str | None:
        """Simple majority: most frequent value wins."""
        if not conclusions:
            return None
        votes = self._count_votes(conclusions)
        if not votes:
            return None
        max_val = max(votes, key=votes.get)  # type: ignore[arg-type]
        total = sum(votes.values())
        if votes[max_val] > total / 2:
            return max_val
        return None

    def _weighted_vote(
        self,
        conclusions: list[SchoolConclusion],
        configs: dict[str, SchoolConfig],
    ) -> str | None:
        """Weighted majority: votes weighted by SchoolConfig.consensus_weight."""
        if not conclusions:
            return None
        weighted: dict[str, float] = {}
        for c in conclusions:
            cfg = configs.get(c.school_name)
            w = cfg.consensus_weight if cfg else 1.0
            weighted[c.value] = weighted.get(c.value, 0.0) + w

        if not weighted:
            return None
        max_val = max(weighted, key=weighted.get)  # type: ignore[arg-type]
        total = sum(weighted.values())
        if weighted[max_val] > total / 2:
            return max_val
        return None

    def _meta_consensus(
        self,
        aspect: str,
        conclusions: list[SchoolConclusion],
        configs: dict[str, SchoolConfig],
    ) -> str | None:
        """Meta-rule consensus: check if a meta-rule gives priority to one answer."""
        if aspect == "调候":
            # If any school has climate priority meta-rule and needs climate,
            # "需调候" wins
            for c in conclusions:
                cfg = configs.get(c.school_name)
                if cfg and "climate_overrides_pattern" in cfg.meta_rule_preferences:
                    if c.value == "需调候":
                        return "需调候"
        return None

    # ── Helpers ──

    @staticmethod
    def _count_votes(conclusions: list[SchoolConclusion]) -> dict[str, int]:
        votes: dict[str, int] = {}
        for c in conclusions:
            votes[c.value] = votes.get(c.value, 0) + 1
        return votes

    @staticmethod
    def _compute_agreement(conclusions: list[SchoolConclusion]) -> str:
        values = [c.value for c in conclusions]
        if not values:
            return "无共识"
        unique = set(values)
        total = len(values)
        if len(unique) == 1:
            if total == 4:
                return "四家一致"
            return f"全部一致({total}家)"
        most_common = max(unique, key=values.count)
        count = values.count(most_common)
        if count >= total - 1 and total >= 4:
            return "三家一致"
        if count >= total / 2 and total == 4 and count < total - 1:
            return "两两分歧"
        return "无共识"
