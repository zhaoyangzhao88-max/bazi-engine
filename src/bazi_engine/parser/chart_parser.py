"""
命盘解析器 — ChartParser
==========================
Parse four-pillar strings into a structured BaziChart.
"""

from __future__ import annotations

from bazi_engine.constants import HIDDEN_STEMS, SHI_SHEN_NAMES, STEM_ELEMENT
from bazi_engine.models.chart import BaziChart, Pillar


def _get_ten_god(day_stem: str, target_stem: str) -> str:
    """Compute the ten-god relationship between day_stem and target_stem.

    Uses 五行生克 + 阴阳 to determine the relationship.
    """
    stems = "甲乙丙丁戊己庚辛壬癸"
    day_idx = stems.index(day_stem)
    target_idx = stems.index(target_stem)
    day_yin = day_idx % 2
    target_yin = target_idx % 2

    day_elem = STEM_ELEMENT[day_stem]
    target_elem = STEM_ELEMENT[target_stem]

    from bazi_engine.constants import WUXING_SHENG, WUXING_KE

    if day_elem == target_elem:
        return "比肩" if day_yin == target_yin else "劫财"
    if WUXING_SHENG.get(target_elem) == day_elem:
        return "偏印" if day_yin == target_yin else "正印"
    if WUXING_SHENG.get(day_elem) == target_elem:
        return "食神" if day_yin == target_yin else "伤官"
    if WUXING_KE.get(target_elem) == day_elem:
        return "七杀" if day_yin == target_yin else "正官"
    if WUXING_KE.get(day_elem) == target_elem:
        return "偏财" if day_yin == target_yin else "正财"
    return ""


class ChartParser:
    """Parse four-pillar strings into BaziChart."""

    @staticmethod
    def parse(
        year: str,
        month: str,
        day: str,
        hour: str,
        gender: str = "男",
        day_stem: str | None = None,
    ) -> BaziChart:
        """Parse four pillars into a BaziChart.

        Args:
            year: Year pillar, e.g. ``"甲子"``.
            month: Month pillar, e.g. ``"丙寅"``.
            day: Day pillar, e.g. ``"戊午"``.
            hour: Hour pillar, e.g. ``"庚申"``.
            gender: ``"男"`` or ``"女"``.
            day_stem: Override day stem (default: first char of day pillar).

        Returns:
            Fully computed BaziChart with ten-gods and five-elements.
        """
        year_pillar = ChartParser._make_pillar(year)
        month_pillar = ChartParser._make_pillar(month)
        day_pillar = ChartParser._make_pillar(day)
        hour_pillar = ChartParser._make_pillar(hour)

        if day_stem is None:
            day_stem = day[0] if day else ""

        # Ten-god counts (global, including hidden stems)
        ten_gods_count: dict[str, int] = {name: 0 for name in SHI_SHEN_NAMES}
        all_stems: list[tuple[str, str]] = []

        # Four heavenly stems
        for p in [year_pillar, month_pillar, day_pillar, hour_pillar]:
            if p.stem:
                all_stems.append((p.stem, "天干"))

        # Hidden stems from branches
        hidden_stems_detail: dict[str, list[tuple[str, str]]] = {}
        for p in [year_pillar, month_pillar, day_pillar, hour_pillar]:
            if p.branch and p.branch in HIDDEN_STEMS:
                hidden_stems_detail[p.branch] = HIDDEN_STEMS[p.branch]
                for hs, qi in HIDDEN_STEMS[p.branch]:
                    all_stems.append((hs, f"{p.branch}藏干({qi})"))

        # Compute ten-gods
        for stem, _source in all_stems:
            god = _get_ten_god(day_stem, stem)
            if god and god in ten_gods_count:
                ten_gods_count[god] += 1

        # Five-element counts
        element_count: dict[str, int] = {e: 0 for e in "木火土金水"}
        for stem, _ in all_stems:
            elem = STEM_ELEMENT.get(stem)
            if elem:
                element_count[elem] += 1
        five_elements = {k: v for k, v in element_count.items() if v > 0}

        return BaziChart(
            year_pillar=year_pillar,
            month_pillar=month_pillar,
            day_pillar=day_pillar,
            hour_pillar=hour_pillar,
            day_stem=day_stem,
            day_branch=day_pillar.branch,
            month_branch=month_pillar.branch,
            gender=gender,
            ten_gods=ten_gods_count,
            five_elements=five_elements,
            hidden_stems_detail=hidden_stems_detail,
        )

    @staticmethod
    def _make_pillar(pillar_str: str) -> Pillar:
        """Create a Pillar from a two-character string like ``"甲子"``."""
        if not pillar_str or len(pillar_str) < 2:
            return Pillar(stem="", branch="")
        stem = pillar_str[0]
        branch = pillar_str[1]
        hidden = {s: q for s, q in HIDDEN_STEMS.get(branch, [])}
        return Pillar(stem=stem, branch=branch, hidden_stems=hidden)
