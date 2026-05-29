"""Tests for EvalContext."""

from bazi_engine.eval.context import EvalContext
from bazi_engine.facts.fact_graph import FactGraph
from bazi_engine.models.fact import BaseFact, FactSource, FactType


def test_eval_context_creation():
    ctx = EvalContext(fact_graph=FactGraph())
    assert ctx is not None


def test_has_fact():
    fg = FactGraph()
    fact = BaseFact(
        id="test",
        canonical_symbol="test",
        fact_type=FactType.BOOLEAN,
        value=True,
        confidence=1.0,
        source=FactSource.RAW,
    )
    fg.add_fact(fact)
    ctx = EvalContext(fact_graph=fg)
    assert ctx.has_fact("test")


def test_has_fact_false():
    ctx = EvalContext(fact_graph=FactGraph())
    assert not ctx.has_fact("nonexistent")


def test_get_fact():
    fg = FactGraph()
    fact = BaseFact(
        id="val",
        canonical_symbol="val",
        fact_type=FactType.SCALAR,
        value=42,
        confidence=1.0,
        source=FactSource.RAW,
    )
    fg.add_fact(fact)
    ctx = EvalContext(fact_graph=fg)
    result = ctx.get_fact("val")
    assert result is not None
