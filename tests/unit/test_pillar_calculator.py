"""Tests for PillarCalculator."""

import pytest

from bazi_engine.calculator.pillar_calculator import (
    PillarCalculator,
    compute_pillars,
    build_pillar_strings,
    gender_to_chinese,
)


# ── Basic structural tests ─────────────────────────────────


def test_compute_pillars_basic():
    pillars = compute_pillars("1990-05-15", "10:30", "male")
    assert "year" in pillars
    assert "month" in pillars
    assert "day" in pillars
    assert "hour" in pillars
    for key in ("year", "month", "day", "hour"):
        assert "gan" in pillars[key]
        assert "zhi" in pillars[key]


def test_build_pillar_strings():
    pillars = compute_pillars("1990-05-15", "10:30", "male")
    strs = build_pillar_strings(pillars)
    for key in ("year", "month", "day", "hour"):
        assert len(strs[key]) == 2
        assert strs[key][0] in "甲乙丙丁戊己庚辛壬癸"
        assert strs[key][1] in "子丑寅卯辰巳午未申酉戌亥"


def test_gender_to_chinese():
    assert gender_to_chinese("male") == "男"
    assert gender_to_chinese("female") == "女"


def test_pillar_calculator_compute():
    result = PillarCalculator.compute("1990-05-15", "10:30")
    assert result.year.gan in "甲乙丙丁戊己庚辛壬癸"
    assert result.year.zhi in "子丑寅卯辰巳午未申酉戌亥"


def test_different_dates_different_pillars():
    p1 = compute_pillars("1990-01-01", "00:00", "male")
    p2 = compute_pillars("2000-06-15", "12:00", "male")
    # Different dates should produce different pillars (very likely)
    s1 = build_pillar_strings(p1)
    s2 = build_pillar_strings(p2)
    assert s1["day"] != s2["day"] or s1["year"] != s2["year"]


# ── Golden test cases — verified correct pillars ───────────
#
# Each case is verified against the 五虎遁 (month stem),
# 节气 boundaries (month branch), and 立春 year boundary.


def _pillars_str(date: str, time: str) -> dict[str, str]:
    """Helper: compute pillars and return as two-char strings."""
    return build_pillar_strings(compute_pillars(date, time, "male"))


@pytest.mark.parametrize(
    "date,time,year,month,day,hour",
    [
        # User-verified: 1971-03-08 17:15 — month should be 辛卯 (惊蛰后, 清明前)
        ("1971-03-08", "17:15", "辛亥", "辛卯", "壬辰", "己酉"),
        # 1993-05-15: 立夏后芒种前 → 巳月, 癸酉年
        ("1993-05-15", "10:00", "癸酉", "丁巳", "丙申", "癸巳"),
        # 1993-06-04: 立夏后芒种前 → 巳月, 癸酉年
        ("1993-06-04", "12:00", "癸酉", "丁巳", "丙辰", "甲午"),
        # 1990-05-15: 立夏后芒种前 → 巳月, 庚午年
        ("1990-05-15", "10:30", "庚午", "辛巳", "庚辰", "辛巳"),
        # 2024-01-20: 小寒后立春前 → 丑月, 癸卯年(effective, before 立春)
        ("2024-01-20", "12:00", "癸卯", "乙丑", "癸未", "戊午"),
    ],
)
def test_golden_pillars(date, time, year, month, day, hour):
    """Verify all four pillars against known-correct values."""
    s = _pillars_str(date, time)
    assert s["year"] == year, f"{date} year: expected {year}, got {s['year']}"
    assert s["month"] == month, f"{date} month: expected {month}, got {s['month']}"
    assert s["day"] == day, f"{date} day: expected {day}, got {s['day']}"
    assert s["hour"] == hour, f"{date} hour: expected {hour}, got {s['hour']}"


# ── 立春 year boundary tests ───────────────────────────────


def test_lichun_year_boundary_before():
    """Birth before 立春 should use previous year's stem-branch."""
    # 1993-02-02 is before 立春 1993 (around Feb 4)
    s = _pillars_str("1993-02-02", "12:00")
    assert s["year"] == "壬申", "Before 立春 1993 → should be 壬申 (1992)"


def test_lichun_year_boundary_jan():
    """January birth should always use previous year."""
    # 1993-01-15 is well before 立春
    s = _pillars_str("1993-01-15", "12:00")
    assert s["year"] == "壬申", "Jan 1993 → should be 壬申 (1992)"


def test_lichun_year_boundary_month_stem():
    """Month stem for 丑月 uses correct 五虎遁 offset."""
    # 壬申 year (offset=8), 丑月: (8 + (1-2)%12) % 10 = (8+11)%10 = 9 → 癸
    s = _pillars_str("1993-01-15", "12:00")
    assert s["month"] == "癸丑", "壬申年丑月 should be 癸丑"
