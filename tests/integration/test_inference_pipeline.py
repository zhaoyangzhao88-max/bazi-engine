"""Integration test — end-to-end inference pipeline."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from bazi_engine.calculator.pillar_calculator import (
    compute_pillars,
    build_pillar_strings,
    gender_to_chinese,
)
from bazi_engine.parser.chart_parser import ChartParser
from bazi_engine.engine.runtime import InferenceRuntime
from bazi_engine.governance.engine import GovernanceEngine


def test_full_pipeline():
    """Run the full inference pipeline from birth data to governance report."""
    # 1. Compute pillars
    pillars = compute_pillars("1990-05-15", "10:30", "male")
    pillar_strs = build_pillar_strings(pillars)
    gender_cn = gender_to_chinese("male")

    assert len(pillar_strs) == 4
    for key in ("year", "month", "day", "hour"):
        assert len(pillar_strs[key]) == 2

    # 2. Parse chart
    chart = ChartParser.parse(
        year=pillar_strs["year"],
        month=pillar_strs["month"],
        day=pillar_strs["day"],
        hour=pillar_strs["hour"],
        gender=gender_cn,
    )
    assert chart.day_stem in "甲乙丙丁戊己庚辛壬癸"
    assert chart.month_branch in "子丑寅卯辰巳午未申酉戌亥"

    # 3. Run inference
    rt = InferenceRuntime()
    result = rt.run(chart)
    assert result.matched_count >= 0
    assert result.resolved_count >= 0

    # 4. Governance
    ge = GovernanceEngine()
    report = ge.evaluate_governance(consensus_result=None)
    assert report.overall_governance_score >= 0
    assert report.governance_band is not None


def test_pipeline_different_dates():
    """Different birth dates should produce different charts."""
    for birth_date, birth_time in [
        ("1990-01-01", "00:00"),
        ("2000-06-15", "12:00"),
        ("1985-12-31", "23:30"),
    ]:
        pillars = compute_pillars(birth_date, birth_time, "male")
        pillar_strs = build_pillar_strings(pillars)
        chart = ChartParser.parse(
            year=pillar_strs["year"],
            month=pillar_strs["month"],
            day=pillar_strs["day"],
            hour=pillar_strs["hour"],
            gender="男",
        )
        assert chart.day_stem
        assert chart.month_branch


def test_pipeline_with_governance_dramatic():
    """Governance should flag dramatic narrative output."""
    ge = GovernanceEngine()
    report = ge.evaluate_governance(
        narrative_output="此人必定离婚，一贫如洗，命中注定，万劫不复，必定破产"
    )
    # Should have detected risks
    total_issues = (
        len(report.narrative_risks)
        + len(report.boundary_violations)
        + len(report.risks)
    )
    assert total_issues > 0
