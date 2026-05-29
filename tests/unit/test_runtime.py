"""Tests for InferenceRuntime."""

from bazi_engine.engine.runtime import InferenceRuntime, InferenceState


def test_runtime_creation():
    rt = InferenceRuntime()
    assert rt.state == InferenceState.IDLE


def test_runtime_load_rules(sample_rules):
    rt = InferenceRuntime()
    rt.load_rules(sample_rules)
    assert rt.state == InferenceState.LOADED


def test_runtime_run(sample_chart, sample_rules):
    rt = InferenceRuntime()
    rt.load_rules(sample_rules)
    result = rt.run(sample_chart)
    assert result is not None
    assert isinstance(result.matched_count, int)
    assert isinstance(result.resolved_count, int)


def test_runtime_run_multi_school(sample_chart, sample_rules):
    rt = InferenceRuntime()
    rt.load_rules(sample_rules)
    results = rt.run_multi_school(sample_chart)
    assert isinstance(results, dict)
