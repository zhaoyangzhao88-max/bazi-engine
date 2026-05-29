"""Tests for ChartParser."""

from bazi_engine.parser.chart_parser import ChartParser


def test_parse_basic():
    chart = ChartParser.parse(
        year="甲子", month="丙寅", day="戊午", hour="庚申"
    )
    assert chart.day_stem == "戊"
    assert chart.month_branch == "寅"


def test_parse_gender():
    chart = ChartParser.parse(
        year="庚辰", month="戊寅", day="甲午", hour="丙寅", gender="女"
    )
    assert chart.gender == "女"


def test_parse_ten_gods_computed():
    chart = ChartParser.parse(
        year="甲子", month="丙寅", day="戊午", hour="庚申"
    )
    assert isinstance(chart.ten_gods, dict)
    assert len(chart.ten_gods) > 0


def test_parse_five_elements_computed():
    chart = ChartParser.parse(
        year="甲子", month="丙寅", day="戊午", hour="庚申"
    )
    assert isinstance(chart.five_elements, dict)
    assert "木" in chart.five_elements or "火" in chart.five_elements


def test_parse_day_stem_override():
    chart = ChartParser.parse(
        year="甲子", month="丙寅", day="戊午", hour="庚申", day_stem="甲"
    )
    assert chart.day_stem == "甲"


def test_parse_hidden_stems():
    chart = ChartParser.parse(
        year="甲子", month="丙寅", day="戊午", hour="庚申"
    )
    # Each pillar should have hidden_stems
    assert chart.year_pillar.hidden_stems is not None
    assert chart.month_pillar.hidden_stems is not None
