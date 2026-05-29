"""
命盘数据模型 — BaziChart & Pillar
==================================
Structured representation of a BaZi (四柱八字) chart for rule engine consumption.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from bazi_engine.constants import (
    HIDDEN_STEMS,
    SHI_SHEN_COMPOSITE,
    STEM_ELEMENT,
    BRANCH_ELEMENT,
)


@dataclass
class Pillar:
    """Single pillar (年/月/日/时柱).

    Attributes:
        stem: Heavenly stem (天干), e.g. '甲'.
        branch: Earthly branch (地支), e.g. '子'.
        hidden_stems: branch → {stem: qi_type}, e.g. {'癸': '本气'}.
    """

    stem: str
    branch: str
    hidden_stems: dict[str, str] = field(default_factory=dict)

    @property
    def as_str(self) -> str:
        """Return pillar as two-character string, e.g. '甲子'."""
        return f"{self.stem}{self.branch}"


@dataclass
class BaziChart:
    """Standardized BaZi chart — the primary input to the rule engine.

    Attributes:
        year_pillar: Year pillar (年柱).
        month_pillar: Month pillar (月柱).
        day_pillar: Day pillar (日柱).
        hour_pillar: Hour pillar (时柱).
        day_stem: Day master stem (日干), redundant for convenience.
        day_branch: Day branch (日支), redundant.
        month_branch: Month branch (月支), redundant.
        gender: '男' or '女'.
        ten_gods: Global ten-god counts (含地支藏干).
        five_elements: Five-element counts.
        hidden_stems_detail: branch → [(stem, qi_type)] detail.
        gods: List of detected 神煞 (shen-sha).
        dayun: Optional 大运 data for temporal inference.
    """

    year_pillar: Pillar
    month_pillar: Pillar
    day_pillar: Pillar
    hour_pillar: Pillar

    day_stem: str
    day_branch: str
    month_branch: str
    gender: str

    ten_gods: dict[str, int] = field(default_factory=dict)
    five_elements: dict[str, int] = field(default_factory=dict)
    hidden_stems_detail: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    gods: list[str] = field(default_factory=list)
    dayun: list[dict] = field(default_factory=list)

    # ── Query Methods ───────────────────────────────────────

    def ten_god_count(self, name: str) -> int:
        """Get ten-god count, auto-expanding composite names.

        E.g. ``ten_god_count("官杀")`` returns 正官 + 七杀.
        """
        if name in SHI_SHEN_COMPOSITE:
            return sum(self.ten_gods.get(n, 0) for n in SHI_SHEN_COMPOSITE[name])
        return self.ten_gods.get(name, 0)

    def element_count(self, element: str) -> int:
        """Get five-element count."""
        return self.five_elements.get(element, 0)

    def count_roots_for(self, stem: str) -> int:
        """Count how many hidden stems share the same element as *stem*.

        Used to determine 通根 (rooting strength) of the day master.
        """
        target_element = STEM_ELEMENT.get(stem, "")
        if not target_element:
            return 0
        count = 0
        for pillar in self._all_pillars():
            for hs, _ in self.hidden_stems_detail.get(pillar.branch, []):
                if STEM_ELEMENT.get(hs) == target_element:
                    count += 1
        return count

    def is_order_supporting(self) -> bool:
        """Check whether the day master is supported by the month branch element.

        Returns True when day-stem element == month-branch element (得令).
        """
        day_elem = STEM_ELEMENT.get(self.day_stem)
        month_elem = BRANCH_ELEMENT.get(self.month_branch)
        return day_elem is not None and day_elem == month_elem

    def copy(self) -> BaziChart:
        """Deep-copy this chart."""
        return copy.deepcopy(self)

    def with_overrides(self, **kwargs: object) -> BaziChart:
        """Return a modified copy without mutating the original."""
        new = self.copy()
        for key, value in kwargs.items():
            if hasattr(new, key):
                setattr(new, key, value)
        return new

    @property
    def four_pillars_str(self) -> str:
        """Four pillars as space-separated string, e.g. '甲子 丙寅 戊午 庚申'."""
        return " ".join(p.as_str for p in self._all_pillars())

    @property
    def all_pillars(self) -> list[Pillar]:
        """List of all four pillars in order: year, month, day, hour."""
        return self._all_pillars()

    def _all_pillars(self) -> list[Pillar]:
        return [self.year_pillar, self.month_pillar, self.day_pillar, self.hour_pillar]
