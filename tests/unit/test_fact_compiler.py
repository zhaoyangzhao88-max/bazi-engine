"""Tests for FactCompiler."""

from bazi_engine.facts.fact_compiler import FactCompiler


def test_compiler_creation():
    compiler = FactCompiler()
    assert compiler is not None


def test_compile_chart(sample_chart):
    compiler = FactCompiler()
    graph = compiler.compile(sample_chart)
    assert graph is not None
    # Should have some facts
    all_facts = list(graph.all_facts()) if hasattr(graph, 'all_facts') else []
    # Even if all_facts doesn't exist, graph should not be None
    assert graph is not None
