"""
Shared test fixtures for bazi-engine test suite.
=====================================================
"""

import os
import sys

import pytest

# Ensure src is on path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


@pytest.fixture
def sample_pillar_strings():
    """Standard 4-pillar strings for a known chart."""
    return {
        "year": "庚辰",
        "month": "戊寅",
        "day": "甲午",
        "hour": "丙寅",
    }


@pytest.fixture
def sample_chart(sample_pillar_strings):
    """A parsed BaziChart from known pillars."""
    from bazi_engine.parser.chart_parser import ChartParser

    return ChartParser.parse(
        year=sample_pillar_strings["year"],
        month=sample_pillar_strings["month"],
        day=sample_pillar_strings["day"],
        hour=sample_pillar_strings["hour"],
        gender="男",
    )


@pytest.fixture
def sample_fact_graph(sample_chart):
    """A FactGraph compiled from the sample chart."""
    from bazi_engine.facts.fact_compiler import FactCompiler

    compiler = FactCompiler()
    return compiler.compile(sample_chart)


@pytest.fixture
def sample_rules():
    """A minimal rule set for testing."""
    return [
        {
            "id": "test_rule_001",
            "name": "甲木生寅月",
            "layer": 1,
            "priority": 10,
            "condition": {
                "all": [
                    {"ten_shen": {"day_stem": "甲"}},
                    {"ten_shen": {"month_branch": "寅"}},
                ]
            },
            "result": {
                "texts": ["甲木日主生于寅月，得令"],
                "aspects": ["身旺"],
            },
            "schools": ["徐乐吾", "梁湘润", "袁树珊", "韦千里"],
        },
    ]


@pytest.fixture
def sample_intake_payload():
    """Sample API intake payload."""
    return {
        "name": "测试",
        "gender": "male",
        "birth_year": 1990,
        "birth_month": 5,
        "birth_day": 15,
        "birth_hour": 10,
        "birth_minute": 30,
        "birthPlace": "北京",
    }
