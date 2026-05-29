"""Tests for FactGraph."""

from bazi_engine.facts.fact_graph import FactGraph
from bazi_engine.models.fact import BaseFact, FactSource, FactType


def test_fact_graph_creation():
    fg = FactGraph()
    assert fg is not None


def test_add_raw_fact():
    fg = FactGraph()
    fact = BaseFact(
        id="test_raw",
        canonical_symbol="test",
        fact_type=FactType.BOOLEAN,
        value=True,
        confidence=1.0,
        source=FactSource.RAW,
    )
    fg.add_fact(fact)
    assert fg.get("test_raw") is not None


def test_add_derived_fact():
    fg = FactGraph()
    raw = BaseFact(
        id="raw_1",
        canonical_symbol="raw",
        fact_type=FactType.BOOLEAN,
        value=True,
        confidence=1.0,
        source=FactSource.RAW,
    )
    fg.add_fact(raw)
    derived = BaseFact(
        id="derived_1",
        canonical_symbol="derived",
        fact_type=FactType.SCALAR,
        value=0.8,
        confidence=0.9,
        source=FactSource.DERIVED,
        derived_from=("raw_1",),
    )
    fg.add_fact(derived)
    assert fg.get("derived_1") is not None


def test_get_fact():
    fg = FactGraph()
    fact = BaseFact(
        id="val_test",
        canonical_symbol="val",
        fact_type=FactType.SCALAR,
        value=42.0,
        confidence=1.0,
        source=FactSource.RAW,
    )
    fg.add_fact(fact)
    result = fg.get("val_test")
    assert result is not None
    assert result.value == 42.0


def test_idempotent_add():
    fg = FactGraph()
    fact = BaseFact(
        id="idem",
        canonical_symbol="idem",
        fact_type=FactType.BOOLEAN,
        value=True,
        confidence=1.0,
        source=FactSource.RAW,
    )
    fg.add_fact(fact)
    fg.add_fact(fact)  # Should not raise
    assert fg.get("idem") is not None


def test_get_nonexistent():
    fg = FactGraph()
    assert fg.get("nonexistent") is None


def test_get_by_symbol():
    fg = FactGraph()
    fact = BaseFact(
        id="sym_test",
        canonical_symbol="my_symbol",
        fact_type=FactType.BOOLEAN,
        value=True,
        confidence=1.0,
        source=FactSource.RAW,
    )
    fg.add_fact(fact)
    results = fg.get_by_symbol("my_symbol")
    assert len(results) == 1
