"""Tests for BaziChart model."""

from bazi_engine.models.chart import BaziChart, Pillar


def test_pillar_creation():
    p = Pillar(stem="甲", branch="子", hidden_stems={"癸": "本气"})
    assert p.stem == "甲"
    assert p.branch == "子"
    assert "癸" in p.hidden_stems


def test_chart_day_stem(sample_chart):
    assert sample_chart.day_stem == "甲"


def test_chart_month_branch(sample_chart):
    assert sample_chart.month_branch == "寅"


def test_chart_has_four_pillars(sample_chart):
    assert sample_chart.year_pillar is not None
    assert sample_chart.month_pillar is not None
    assert sample_chart.day_pillar is not None
    assert sample_chart.hour_pillar is not None


def test_chart_ten_god_count(sample_chart):
    assert isinstance(sample_chart.ten_gods, dict)


def test_chart_five_elements(sample_chart):
    assert isinstance(sample_chart.five_elements, dict)
    total = sum(sample_chart.five_elements.values())
    assert total > 0


def test_chart_gender(sample_chart):
    assert sample_chart.gender == "男"
