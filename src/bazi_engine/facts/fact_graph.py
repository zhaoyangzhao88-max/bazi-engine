"""
FactGraph — Frozen Fact Dependency Graph
==========================================
Core container for all facts with networkx-powered DAG.
Facts are added once during compilation, then read-only during inference.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import networkx as nx

from bazi_engine.models.fact import BaseFact, FactSource, FactType


@dataclass
class FactExplanation:
    """Human-readable explanation of a fact's derivation."""

    fact_id: str
    canonical_symbol: str
    value: Any
    confidence: float
    fact_type: str
    source: str
    school: str | None
    derivation_chain: list[dict]
    evidence: str

    def to_text(self) -> str:
        lines = [
            f"{self.canonical_symbol} = {self.value}",
            f"  type: {self.fact_type} | source: {self.source} | confidence: {self.confidence:.2f}",
        ]
        if self.school:
            lines.append(f"  school: {self.school}")
        if self.derivation_chain:
            lines.append("  derivation chain (from leaves to this fact):")
            for step in self.derivation_chain:
                lines.append(f"    ← {step['symbol']} = {step['value']} (conf={step['confidence']:.2f})")
        if self.evidence:
            lines.append(f"  note: {self.evidence}")
        return "\n".join(lines)


class FactGraph:
    """Canonical fact dependency graph.

    Facts flow through four tiers::

        RAW (leaves) → COMPILED (counts) → DERIVED (身旺…) → META (overrides)

    Facts are stored in a dict; dependencies are tracked in a networkx DiGraph.
    The DAG is validated on each add — cycles are rejected.
    """

    def __init__(self, name: str = "unnamed") -> None:
        self.name = name
        self._facts: dict[str, BaseFact] = {}
        self._dag: nx.DiGraph = nx.DiGraph()
        self._symbol_index: dict[str, list[str]] = {}

    # ── Properties ──────────────────────────────────────────

    @property
    def facts(self) -> dict[str, BaseFact]:
        return dict(self._facts)

    @property
    def dag(self) -> nx.DiGraph:
        return self._dag.copy()

    @property
    def symbol_index(self) -> dict[str, list[str]]:
        return {k: list(v) for k, v in self._symbol_index.items()}

    # ── Fact management ─────────────────────────────────────

    def add_fact(self, fact: BaseFact) -> None:
        """Add a fact to the graph.

        Raises ValueError if:
        - A conflicting fact with the same ID already exists
        - The fact's ``derived_from`` references don't exist
        - Adding would create a dependency cycle
        """
        # Idempotency check
        if fact.id in self._facts:
            existing = self._facts[fact.id]
            if existing.value == fact.value and existing.fact_type == fact.fact_type:
                return
            raise ValueError(
                f"Fact '{fact.id}' already exists with different value. "
                f"Existing: {existing.value!r}, New: {fact.value!r}."
            )

        # Validate dependencies exist
        missing = [dep for dep in fact.derived_from if dep not in self._facts]
        if missing:
            raise ValueError(f"Fact '{fact.id}' depends on unknown facts: {missing}")

        # Check for cycles
        self._dag.add_node(fact.id)
        for dep in fact.derived_from:
            self._dag.add_node(dep)
            self._dag.add_edge(fact.id, dep)

        try:
            cycle = nx.find_cycle(self._dag, orientation="original")
            self._dag.remove_node(fact.id)
            cycle_ids = [f"{u}→{v}" for u, v, _ in cycle]
            raise ValueError(f"Adding fact '{fact.id}' would create a cycle: {cycle_ids}")
        except nx.NetworkXNoCycle:
            pass

        self._facts[fact.id] = fact

        # Update symbol index
        sym = fact.canonical_symbol
        if sym not in self._symbol_index:
            self._symbol_index[sym] = []
        if fact.id not in self._symbol_index[sym]:
            self._symbol_index[sym].append(fact.id)

    # ── Query ───────────────────────────────────────────────

    def get(self, fact_id: str) -> BaseFact | None:
        return self._facts.get(fact_id)

    def __getitem__(self, fact_id: str) -> BaseFact:
        return self._facts[fact_id]

    def __contains__(self, fact_id: str) -> bool:
        return fact_id in self._facts

    def __len__(self) -> int:
        return len(self._facts)

    def __iter__(self) -> Iterator[BaseFact]:
        return iter(self._facts.values())

    def get_by_symbol(self, canonical_symbol: str) -> list[BaseFact]:
        """Get all facts with a given canonical symbol (across schools)."""
        ids = self._symbol_index.get(canonical_symbol, [])
        return [self._facts[fid] for fid in ids]

    def get_by_symbol_and_school(
        self, canonical_symbol: str, school: str | None = None
    ) -> BaseFact | None:
        """Get a fact by symbol and optional school namespace.

        Returns school-agnostic fact first, then school-specific match.
        """
        facts = self.get_by_symbol(canonical_symbol)
        if not facts:
            return None
        if school is not None:
            for f in facts:
                if f.school_namespace == school:
                    return f
            return None
        for f in facts:
            if f.school_namespace is None:
                return f
        return facts[0]

    def get_fact_value(self, symbol: str, school: str | None = None) -> Any | None:
        """Convenience: get the value of a fact by symbol, or None if not found."""
        fact = self.get_by_symbol_and_school(symbol, school)
        return fact.value if fact is not None else None

    def find_by_type(self, fact_type: FactType) -> list[BaseFact]:
        return [f for f in self._facts.values() if f.fact_type == fact_type]

    def find_by_source(self, source: FactSource) -> list[BaseFact]:
        return [f for f in self._facts.values() if f.source == source]

    def find_by_school(self, school: str) -> list[BaseFact]:
        return [f for f in self._facts.values() if f.school_namespace == school]

    # ── Graph traversal ─────────────────────────────────────

    def trace(self, fact_id: str) -> list[BaseFact]:
        """Walk the dependency chain from fact_id back to raw facts.

        Returns facts in topological order (leaves first).
        """
        if fact_id not in self._facts:
            return []
        deps = nx.descendants(self._dag, fact_id)
        sub_nodes = deps | {fact_id}
        try:
            order = list(nx.topological_sort(self._dag.subgraph(sub_nodes)))
        except nx.NetworkXError:
            order = list(sub_nodes)
        return [self._facts[fid] for fid in order if fid in self._facts]

    def dependencies_of(self, fact_id: str) -> list[BaseFact]:
        """Get immediate dependencies of a fact."""
        if fact_id not in self._facts:
            return []
        return [self._facts[d] for d in self._dag.successors(fact_id) if d in self._facts]

    def dependents_of(self, fact_id: str) -> list[BaseFact]:
        """Get facts that depend on this fact."""
        if fact_id not in self._facts:
            return []
        return [self._facts[d] for d in self._dag.predecessors(fact_id) if d in self._facts]

    def raw_facts(self) -> list[BaseFact]:
        return self.find_by_source(FactSource.RAW)

    def derived_facts(self) -> list[BaseFact]:
        return [f for f in self._facts.values() if f.source != FactSource.RAW]

    def max_depth(self) -> int:
        """Maximum derivation depth in the DAG."""
        raw_ids = {f.id for f in self.raw_facts()}
        if not raw_ids or not self._facts:
            return 0
        best = 0
        for fid, fact in self._facts.items():
            if fact.source == FactSource.RAW:
                continue
            for leaf in raw_ids:
                if nx.has_path(self._dag, fid, leaf):
                    try:
                        depth = len(nx.shortest_path(self._dag, fid, leaf))
                        best = max(best, depth)
                    except nx.NetworkXError:
                        pass
        return best

    # ── Explain ─────────────────────────────────────────────

    def explain(self, fact_id: str) -> FactExplanation | None:
        """Generate a human-readable explanation for a fact."""
        fact = self._facts.get(fact_id)
        if fact is None:
            return None
        chain = self._build_chain(fact_id)
        return FactExplanation(
            fact_id=fact.id,
            canonical_symbol=fact.canonical_symbol,
            value=fact.value,
            confidence=fact.confidence,
            fact_type=fact.fact_type.value,
            source=fact.source.value,
            school=fact.school_namespace,
            derivation_chain=chain,
            evidence=fact.explanation,
        )

    def _build_chain(self, fact_id: str) -> list[dict]:
        trace_facts = self.trace(fact_id)
        return [
            {
                "id": f.id,
                "symbol": f.canonical_symbol,
                "value": f.value,
                "confidence": f.confidence,
                "source": f.source.value,
            }
            for f in trace_facts
            if f.id != fact_id
        ]

    def explain_text(self, fact_id: str) -> str:
        exp = self.explain(fact_id)
        if exp is None:
            return f"Fact '{fact_id}' not found."
        return exp.to_text()

    # ── Serialization ───────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "facts": [f.to_dict() for f in self._facts.values()],
            "edges": [{"from": u, "to": v} for u, v in self._dag.edges()],
            "stats": self.stats(),
        }

    def export_json(self, path: str | Path) -> None:
        with open(path, "w", encoding="utf-8") as fp:
            json.dump(self.to_dict(), fp, ensure_ascii=False, indent=2)

    @classmethod
    def from_dict(cls, d: dict) -> FactGraph:
        g = cls(name=d.get("name", "imported"))
        for f_dict in d.get("facts", []):
            g.add_fact(BaseFact.from_dict(f_dict))
        return g

    @classmethod
    def from_json(cls, path: str | Path) -> FactGraph:
        with open(path, "r", encoding="utf-8") as fp:
            return cls.from_dict(json.load(fp))

    # ── Statistics ──────────────────────────────────────────

    def stats(self) -> dict[str, Any]:
        type_counts: dict[str, int] = {}
        source_counts: dict[str, int] = {}
        school_counts: dict[str, int] = {}
        for f in self._facts.values():
            type_counts[f.fact_type.value] = type_counts.get(f.fact_type.value, 0) + 1
            source_counts[f.source.value] = source_counts.get(f.source.value, 0) + 1
            ns = f.school_namespace or "school-agnostic"
            school_counts[ns] = school_counts.get(ns, 0) + 1

        return {
            "total_facts": len(self._facts),
            "total_edges": self._dag.number_of_edges(),
            "fact_types": type_counts,
            "sources": source_counts,
            "schools": school_counts,
            "max_depth": self.max_depth(),
            "raw_fact_count": len(self.raw_facts()),
            "derived_fact_count": len(self.derived_facts()),
        }

    def is_valid(self) -> bool:
        """Quick structural validity check."""
        try:
            nx.find_cycle(self._dag)
            return False  # cycle found
        except nx.NetworkXNoCycle:
            return True
