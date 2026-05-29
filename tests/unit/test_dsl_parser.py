"""Tests for DSL parser."""

from bazi_engine.parser.dsl_parser import ConditionParser


def test_parse_all_condition():
    node = ConditionParser.parse({"all": []})
    assert node is not None


def test_parse_any_condition():
    node = ConditionParser.parse({"any": []})
    assert node is not None


def test_parse_not_condition():
    node = ConditionParser.parse({"not": {}})
    assert node is not None


def test_parse_ten_shen():
    node = ConditionParser.parse({"ten_shen": {"day_stem": "甲"}})
    assert node is not None


def test_parse_nested():
    node = ConditionParser.parse({
        "all": [
            {"ten_shen": {"day_stem": "甲"}},
            {"any": [
                {"ten_shen": {"month_branch": "寅"}},
                {"ten_shen": {"month_branch": "卯"}},
            ]},
        ]
    })
    assert node is not None
