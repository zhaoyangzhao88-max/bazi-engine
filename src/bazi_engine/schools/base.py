"""
SchoolCompiler — Abstract base for per-school fact compilers.
==============================================================
Each concrete implementation provides school-specific algorithms for:
  - Body strength assessment (compute_body_strength)
  - Pattern determination (assess_pattern)
  - Climate adjustment (apply_climate_rules)
  - Derived facts compilation (compile_derived_facts)
  - Meta facts compilation (compile_meta_facts)

The compile() method:
  1. Runs parent FactCompiler stages 1+2 (raw + structural) into isolated graph.
  2. Calls abstract hooks for school-specific stages 3+4.
  3. Returns the fully isolated FactGraph.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from bazi_engine.models.fact import BaseFact, FactSource, FactType
from bazi_engine.facts.fact_compiler import FactCompiler
from bazi_engine.facts.fact_graph import FactGraph
from bazi_engine.models.chart import BaziChart
from bazi_engine.schools.config import SchoolConfig


@dataclass
class BodyStrengthResult:
    """Result of school-specific body strength computation."""

    raw_score: float
    adjusted_score: float
    is_strong: bool
    level: str  # 极弱/偏弱/中和/偏旺/旺/极旺
    explanation: str


@dataclass
class PatternResult:
    """Result of school-specific pattern/格局 assessment."""

    pattern_type: str
    pattern_god: str
    is_cong_ge: bool = False
    cong_ge_type: str = ""
    explanation: str = ""


@dataclass
class ClimateResult:
    """Result of school-specific climate/调候 analysis."""

    needs_climate: bool
    needs_warm: bool = False
    needs_cool: bool = False
    explanation: str = ""


class SchoolCompiler(ABC):
    """Abstract base for per-school fact compilers.

    Delegates school-agnostic stages 1+2 to an internal FactCompiler,
    then calls abstract hooks for school-specific stages 3+4.

    Each concrete subclass MUST implement all abstract methods with
    school-specific algorithms — no if/elif chains on school name.
    """

    def __init__(self, config: SchoolConfig) -> None:
        self.config = config
        self._base_compiler = FactCompiler()
        self._graph: FactGraph | None = None
        self._chart: BaziChart | None = None
        self._timestamp: str = ""

    @property
    def school_name(self) -> str:
        return self.config.name

    # ── Public API ──

    def compile(self, chart: BaziChart) -> FactGraph:
        """Compile chart into an isolated, school-specific FactGraph."""
        self._chart = chart
        self._timestamp = datetime.now(timezone.utc).isoformat()

        # Stages 1+2: run base compiler into isolated graph
        self._graph = self._base_compiler.compile(chart, schools=[self.config.display_name])

        # Stage 3: School-specific derived facts
        self.compile_derived_facts()

        # Stage 4: School-specific meta facts
        self.compile_meta_facts()

        return self._graph

    # ── Abstract hooks ──

    @abstractmethod
    def compute_body_strength(self) -> BodyStrengthResult:
        """School-specific body strength algorithm."""

    @abstractmethod
    def assess_pattern(self) -> PatternResult:
        """School-specific pattern/格局 assessment."""

    @abstractmethod
    def apply_climate_rules(self) -> ClimateResult:
        """School-specific climate/调候 rules."""

    @abstractmethod
    def compile_derived_facts(self) -> None:
        """Compile ALL derived facts for this school into self._graph."""

    @abstractmethod
    def compile_meta_facts(self) -> None:
        """Compile school-level meta facts (priorities, overrides)."""

    # ── Shared helpers ──

    def _add_fact(
        self,
        fact_id: str,
        symbol: str,
        ftype: FactType,
        value: Any,
        source: FactSource = FactSource.DERIVED,
        deps: tuple[str, ...] = (),
        explanation: str = "",
        confidence: float = 1.0,
        metadata: dict | None = None,
    ) -> BaseFact:
        """Add a fact to the isolated graph with school namespace."""
        meta = {"compiled_at": self._timestamp, "compiler": self.school_name}
        if metadata:
            meta.update(metadata)
        full_id = fact_id if fact_id.startswith("fact.") else f"fact.{fact_id}"
        fact = BaseFact(
            id=full_id,
            canonical_symbol=symbol,
            fact_type=ftype,
            value=value,
            confidence=confidence,
            source=source,
            derived_from=deps,
            school_namespace=self.config.display_name,
            explanation=explanation,
            metadata=meta,
        )
        assert self._graph is not None
        self._graph.add_fact(fact)
        return fact

    def _get_graph(self) -> FactGraph:
        if self._graph is None:
            raise RuntimeError("Graph not initialized. Call compile() first.")
        return self._graph

    def _get_raw(self, symbol: str) -> Any:
        """Get a raw/structural fact value from the graph."""
        g = self._get_graph()
        facts = g.get_by_symbol(symbol)
        if facts:
            return facts[0].value
        return None

    def _get_school_fact(self, symbol: str) -> Any:
        """Get a school-specific fact value."""
        g = self._get_graph()
        fact = g.get_by_symbol_and_school(symbol, self.config.display_name)
        if fact:
            return fact.value
        return None
