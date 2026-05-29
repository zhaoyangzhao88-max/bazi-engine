"""
TemporalOverlayEngine — sexagenary computation, 大运 sequence, pattern detection.
==================================================================================
The heart of the temporal system. Computes:
  - Sexagenary cycle (year/month stem+branch)
  - 大运 (DaYun) sequence from birth chart
  - 流年 (LiuNian) / 流月 (LiuYue) pillar building
  - Temporal pattern detection (杀运/财运/印运/伏吟/反吟/岁运并临/天克地冲)

Simplified for the clean rewrite — no SemanticContext dependency.
"""

from __future__ import annotations

from bazi_engine.constants import (
    BRANCH_CHONG,
    BRANCH_ELEMENT,
    STEM_ELEMENT,
    WUXING_KE,
)
from bazi_engine.facts.fact_tables import get_ten_god
from bazi_engine.temporal.state import (
    DaYunPillar,
    LiuNianPillar,
    LiuYuePillar,
    TemporalState,
)

# Sexagenary cycle constants
_STEMS = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"

# Month branch indices: Gregorian month → branch index in _BRANCHES
# 寅=1(立春~), 卯=2, ..., 丑=12
_MONTH_BRANCH_INDICES: dict[int, int] = {
    1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7,
    7: 8, 8: 9, 9: 10, 10: 11, 11: 0, 12: 1,
}

# 五虎遁: starting stem index of 寅月 for each year stem
# 甲/己→丙(2), 乙/庚→戊(4), 丙/辛→庚(6), 丁/壬→壬(8), 戊/癸→甲(0)
_WUHU_START_MAP: dict[int, int] = {
    0: 2, 5: 2,  # 甲/己
    1: 4, 6: 4,  # 乙/庚
    2: 6, 7: 6,  # 丙/辛
    3: 8, 8: 8,  # 丁/壬
    4: 0, 9: 0,  # 戊/癸
}


class TemporalOverlayEngine:
    """Sexagenary computation, 大运 sequence, and pattern detection.

    Falls back gracefully: all sexagenary and pattern detection work
    without optional engines.
    """

    # ══════════════════════════════════════
    # Sexagenary cycle (pure math)
    # ══════════════════════════════════════

    @staticmethod
    def sexagenary_of_year(year: int) -> tuple[str, str]:
        """Convert Gregorian year to sexagenary stem+branch.

        Formula: (year - 4) % 10 → stem index, (year - 4) % 12 → branch index.
        Year 2024 → 甲辰, 2025 → 乙巳, 2026 → 丙午.
        """
        stem_idx = (year - 4) % 10
        branch_idx = (year - 4) % 12
        return _STEMS[stem_idx], _BRANCHES[branch_idx]

    @staticmethod
    def sexagenary_of_month(year: int, month: int) -> tuple[str, str]:
        """Convert year + month to sexagenary stem+branch (五虎遁 rule).

        Month branch is fixed: 寅=1, 卯=2, ..., 丑=12.
        Month stem is derived from the year stem via 五虎遁.
        """
        year_stem, _ = TemporalOverlayEngine.sexagenary_of_year(year)
        year_stem_idx = _STEMS.index(year_stem)

        start_stem_idx = _WUHU_START_MAP.get(year_stem_idx, 0)
        branch_idx = _MONTH_BRANCH_INDICES[month]
        month_stem_idx = (start_stem_idx + (month - 1)) % 10

        return _STEMS[month_stem_idx], _BRANCHES[branch_idx]

    @staticmethod
    def sexagenary_index(stem: str, branch: str) -> int:
        """Get the 0-based index in the 60-cycle for a stem+branch pair."""
        s = _STEMS.index(stem)
        b = _BRANCHES.index(branch)
        return (s * 6 - b * 5) % 60

    # ══════════════════════════════════════
    # 大运 sequence computation
    # ══════════════════════════════════════

    @staticmethod
    def compute_da_yun_sequence(
        chart: object,
        day_stem: str = "",
        start_age: int = 8,
        direction_override: str | None = None,
    ) -> list[DaYunPillar]:
        """Compute full 大运 sequence from birth chart.

        Determines 顺行/逆行 based on gender + year stem yin-yang.
        Returns 8 pillars covering ~80 years of life.

        Args:
            chart: BaziChart with pillar data.
            day_stem: Day master stem (falls back to chart.day_stem).
            start_age: Age at which first 大运 begins.
            direction_override: "顺行" or "逆行" to override computed direction.
        """
        month_stem = chart.month_pillar.stem  # type: ignore[attr-defined]
        month_branch = chart.month_pillar.branch  # type: ignore[attr-defined]
        ds = day_stem or chart.day_stem  # type: ignore[attr-defined]

        # Direction
        if direction_override is not None:
            forward = direction_override == "顺行"
            direction = direction_override
        else:
            year_stem = chart.year_pillar.stem  # type: ignore[attr-defined]
            gender = chart.gender  # type: ignore[attr-defined]
            from bazi_engine.facts.fact_tables import is_yang_stem

            is_yang_year = is_yang_stem(year_stem)
            is_male = gender in ("男", "male")
            forward = (is_yang_year and is_male) or (not is_yang_year and not is_male)
            direction = "顺行" if forward else "逆行"

        # Starting positions from month pillar
        m_s = _STEMS.index(month_stem)
        m_b = _BRANCHES.index(month_branch)

        pillars: list[DaYunPillar] = []
        for i in range(8):
            if forward:
                s_idx = (m_s + 1 + i) % 10
                b_idx = (m_b + 1 + i) % 12
            else:
                s_idx = (m_s - 1 - i) % 10
                b_idx = (m_b - 1 - i) % 12

            stem = _STEMS[s_idx]
            branch = _BRANCHES[b_idx]
            ten_god = get_ten_god(ds, stem)
            sa = start_age + i * 10

            pillars.append(
                DaYunPillar(
                    stem=stem,
                    branch=branch,
                    start_age=sa,
                    end_age=sa + 10,
                    ten_god=ten_god,
                    direction=direction,
                    index=i,
                )
            )

        return pillars

    @staticmethod
    def get_active_da_yun(
        sequence: list[DaYunPillar], age: int
    ) -> DaYunPillar | None:
        """Get the active 大运 at a given age."""
        for p in sequence:
            if p.start_age <= age < p.end_age:
                return p
        return None

    # ══════════════════════════════════════
    # LiuNian / LiuYue builders
    # ══════════════════════════════════════

    @staticmethod
    def build_liu_nian(year: int, day_stem: str) -> LiuNianPillar:
        """Build a 流年 pillar for a given year."""
        stem, branch = TemporalOverlayEngine.sexagenary_of_year(year)
        ten_god = get_ten_god(day_stem, stem)
        return LiuNianPillar(stem=stem, branch=branch, year=year, ten_god=ten_god)

    @staticmethod
    def build_liu_yue(year: int, month: int, day_stem: str) -> LiuYuePillar:
        """Build a 流月 pillar for a given year and month."""
        stem, branch = TemporalOverlayEngine.sexagenary_of_month(year, month)
        ten_god = get_ten_god(day_stem, stem)
        return LiuYuePillar(
            stem=stem, branch=branch, year=year, month=month, ten_god=ten_god
        )

    # ══════════════════════════════════════
    # Pattern detection
    # ══════════════════════════════════════

    @staticmethod
    def detect_da_yun_patterns(state: TemporalState) -> list[str]:
        """Detect temporal patterns from 大运 overlay."""
        patterns: list[str] = []
        dy = state.da_yun
        if dy is None:
            return patterns

        tg = dy.ten_god
        if "杀" in tg:
            patterns.append("杀运")
        elif "财" in tg:
            patterns.append("财运")
        elif "印" in tg:
            patterns.append("印运")
        elif "食" in tg or "伤" in tg:
            patterns.append("食伤运")
        elif "比" in tg or "劫" in tg:
            patterns.append("比劫运")
        elif "官" in tg:
            patterns.append("官运")

        # 转角: first or last few years of da_yun
        age_in_da_yun = state.age - dy.start_age
        if age_in_da_yun <= 1 or (dy.end_age - state.age) <= 1:
            patterns.append("转角")

        return patterns

    @staticmethod
    def detect_liu_nian_patterns(state: TemporalState) -> list[str]:
        """Detect temporal patterns from 流年 overlay."""
        patterns: list[str] = []
        ln = state.liu_nian
        dy = state.da_yun
        if ln is None:
            return patterns

        tg = ln.ten_god
        if "杀" in tg:
            patterns.append("杀运")
        elif "财" in tg:
            patterns.append("财运")
        elif "食" in tg or "伤" in tg:
            patterns.append("食伤运")
        elif "比" in tg or "劫" in tg:
            patterns.append("比劫运")
        elif "官" in tg:
            patterns.append("官运")
        elif "印" in tg:
            patterns.append("印运")

        # 岁运并临: liu_nian same as da_yun
        if dy and ln.stem == dy.stem and ln.branch == dy.branch:
            patterns.append("岁运并临")

        # 天克地冲: liu_nian stem overcomes da_yun stem AND branches clash
        if dy:
            ln_elem = STEM_ELEMENT.get(ln.stem, "")
            dy_elem = STEM_ELEMENT.get(dy.stem, "")
            stem_clash = WUXING_KE.get(ln_elem) == dy_elem
            branch_clash = BRANCH_CHONG.get(ln.branch) == dy.branch
            if stem_clash and branch_clash:
                patterns.append("天克地冲")

        # 反吟: liu_nian branch clashes with da_yun branch
        if dy and BRANCH_CHONG.get(ln.branch) == dy.branch:
            patterns.append("反吟")

        return patterns
