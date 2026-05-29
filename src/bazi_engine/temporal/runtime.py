"""
TemporalRuntime — main orchestrator for temporal analysis.
==========================================================
Wraps overlay engine, annual flow, and timeline into a unified API.
Simplified for the clean rewrite — no SemanticContext or projection engines.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from bazi_engine.models.chart import BaziChart
from bazi_engine.temporal.annual import AnnualFlowGenerator, AnnualFlowSequence
from bazi_engine.temporal.overlay import TemporalOverlayEngine
from bazi_engine.temporal.state import DaYunPillar, TemporalState
from bazi_engine.temporal.timeline import DestinyTimeline


@dataclass(frozen=True)
class TemporalEvolution:
    """How a single aspect evolves across time."""

    aspect: str  # e.g. "身旺", "财运"
    snapshots: dict[int, str] = field(default_factory=dict)
    key_transition_years: tuple[int, ...] = ()
    trend: str = ""  # "stable" | "transitional" | "cyclic" | "volatile"
    oscillation_magnitude: float = 0.0
    explanation: str = ""

    def to_dict(self) -> dict:
        return {
            "aspect": self.aspect,
            "snapshots": self.snapshots,
            "key_transition_years": list(self.key_transition_years),
            "trend": self.trend,
            "oscillation_magnitude": round(self.oscillation_magnitude, 4),
            "explanation": self.explanation,
        }


class TemporalRuntime:
    """Main orchestrator for the temporal runtime.

    Coordinates overlay engine, annual flow generator, and timeline
    computation through a unified API.

    Usage::

        rt = TemporalRuntime()
        rt.set_chart(chart, birth_year=1990)
        state = rt.run_year(2026)
        timeline = rt.run_timeline()
    """

    def __init__(self, start_age: int = 8) -> None:
        self._overlay = TemporalOverlayEngine()
        self._annual_gen = AnnualFlowGenerator()
        self._chart: BaziChart | None = None
        self._birth_year: int | None = None
        self._day_stem: str = ""
        self._da_yun_sequence: list[DaYunPillar] = []
        self._start_age = start_age

    # ── Setup ──

    def set_chart(
        self,
        chart: BaziChart,
        birth_year: int | None = None,
    ) -> None:
        """Set the BaziChart for temporal analysis."""
        self._chart = chart
        self._day_stem = chart.day_stem
        self._da_yun_sequence = self._overlay.compute_da_yun_sequence(
            chart, start_age=self._start_age
        )

        if birth_year is not None:
            self._birth_year = birth_year
        else:
            self._birth_year = self._infer_birth_year(chart)

    @property
    def birth_year(self) -> int | None:
        return self._birth_year

    @property
    def da_yun_sequence(self) -> list[DaYunPillar]:
        return list(self._da_yun_sequence)

    # ── Single-period analysis ──

    def run_year(self, year: int, month: int | None = None) -> TemporalState:
        """Compute the complete temporal state for a given year."""
        self._require_chart()
        assert self._birth_year is not None

        age = year - self._birth_year

        # Find active 大运
        da_yun = self._overlay.get_active_da_yun(self._da_yun_sequence, age)

        # Build 流年
        liu_nian = self._overlay.build_liu_nian(year, self._day_stem)

        # Build 流月 (optional)
        liu_yue = None
        if month is not None:
            liu_yue = self._overlay.build_liu_yue(year, month, self._day_stem)

        # Build initial state
        state = TemporalState(
            year=year,
            age=age,
            da_yun=da_yun,
            liu_nian=liu_nian,
            liu_yue=liu_yue,
        )

        # Detect patterns
        patterns: list[str] = []
        patterns.extend(self._overlay.detect_da_yun_patterns(state))
        patterns.extend(self._overlay.detect_liu_nian_patterns(state))

        # Build explanation
        explanation = self._build_explanation(state)

        return TemporalState(
            year=year,
            age=age,
            da_yun=da_yun,
            liu_nian=liu_nian,
            liu_yue=liu_yue,
            active_temporal_patterns=tuple(dict.fromkeys(patterns)),  # dedupe
            explanation=explanation,
        )

    def run_da_yun(self, index: int) -> TemporalState:
        """Compute the temporal state at the start of a 大运 step."""
        self._require_chart()
        assert self._birth_year is not None

        if index < 0 or index >= len(self._da_yun_sequence):
            raise ValueError(
                f"大运 index {index} out of range [0, {len(self._da_yun_sequence) - 1}]"
            )

        dy = self._da_yun_sequence[index]
        year = self._birth_year + dy.start_age
        return self.run_year(year)

    # ── Lifecycle analysis ──

    def run_timeline(
        self,
        start_year: int | None = None,
        end_year: int | None = None,
    ) -> DestinyTimeline:
        """Compute the full destiny timeline."""
        self._require_chart()
        return DestinyTimeline.compute(
            self._chart, self._overlay, start_age=self._start_age
        )

    def run_annual_flows(
        self,
        count: int = AnnualFlowGenerator.DEFAULT_COUNT,
    ) -> AnnualFlowSequence:
        """Generate annual flow sequence starting from birth_year + start_age."""
        self._require_chart()
        assert self._birth_year is not None
        return self._annual_gen.generate(
            self._birth_year, self._start_age, count=count
        )

    # ── Comparative analysis ──

    def compare_periods(
        self,
        state1: TemporalState,
        state2: TemporalState,
    ) -> dict:
        """Compare two temporal states and return differences."""
        diffs: dict[str, dict] = {}

        if state1.da_yun and state2.da_yun:
            if state1.da_yun.index != state2.da_yun.index:
                diffs["da_yun"] = {
                    "from": state1.da_yun.to_text(),
                    "to": state2.da_yun.to_text(),
                    "type": "大运转换",
                }

        if state1.liu_nian and state2.liu_nian:
            if state1.liu_nian.ten_god != state2.liu_nian.ten_god:
                diffs["liu_nian"] = {
                    "from": state1.liu_nian.ten_god,
                    "to": state2.liu_nian.ten_god,
                    "type": "流年十神变化",
                }

        p1 = set(state1.active_temporal_patterns)
        p2 = set(state2.active_temporal_patterns)
        new_patterns = p2 - p1
        lost_patterns = p1 - p2
        if new_patterns or lost_patterns:
            diffs["patterns"] = {
                "new": list(new_patterns),
                "lost": list(lost_patterns),
                "type": "时间模式变化",
            }

        return diffs

    def trace_temporal_evolution(
        self,
        aspect: str,
        start_year: int | None = None,
        end_year: int | None = None,
    ) -> TemporalEvolution:
        """Trace how an aspect evolves across a range of years."""
        self._require_chart()
        assert self._birth_year is not None

        if start_year is None:
            start_year = self._birth_year
        if end_year is None:
            end_year = start_year + 60

        snapshots: dict[int, str] = {}
        key_transitions: list[int] = []
        prev_value: str | None = None

        for year in range(start_year, end_year + 1):
            state = self.run_year(year)
            patterns = state.active_temporal_patterns
            value = patterns[0] if patterns else "平运"
            snapshots[year] = value

            if prev_value is not None and value != prev_value:
                key_transitions.append(year)
            prev_value = value

        trend, oscillation = self._analyze_trend(snapshots, key_transitions)

        return TemporalEvolution(
            aspect=aspect,
            snapshots=snapshots,
            key_transition_years=tuple(key_transitions),
            trend=trend,
            oscillation_magnitude=round(oscillation, 4),
            explanation=(
                f"{aspect}在{start_year}-{end_year}年间呈{trend}趋势，"
                f"共{len(key_transitions)}个转折点"
            ),
        )

    # ── Internal ──

    def _require_chart(self) -> None:
        if self._chart is None:
            raise RuntimeError("No chart set. Call set_chart() first.")

    @staticmethod
    def _build_explanation(state: TemporalState) -> str:
        """Build a Chinese explanation of the temporal state."""
        parts: list[str] = []
        if state.da_yun:
            parts.append(
                f"{state.year}年({state.age}岁)，"
                f"行{state.da_yun.stem}{state.da_yun.branch}大运({state.da_yun.ten_god})"
            )
        else:
            parts.append(f"{state.year}年({state.age}岁)")

        if state.liu_nian:
            parts.append(
                f"流年{state.liu_nian.stem}{state.liu_nian.branch}({state.liu_nian.ten_god})"
            )

        patterns = state.active_temporal_patterns
        if patterns:
            parts.append(f"时间模式: {', '.join(patterns)}")

        return "；".join(parts)

    @staticmethod
    def _analyze_trend(
        snapshots: dict[int, str],
        transitions: list[int],
    ) -> tuple[str, float]:
        """Analyze the trend of an aspect from its snapshots."""
        if len(snapshots) < 2:
            return "stable", 0.0

        num_transitions = len(transitions)
        num_years = len(snapshots)
        oscillation = min(1.0, num_transitions / max(1, num_years - 1))

        if oscillation < 0.1:
            return "stable", oscillation
        elif oscillation < 0.3:
            return "transitional", oscillation
        elif oscillation < 0.6:
            return "cyclic", oscillation
        return "volatile", oscillation

    @staticmethod
    def _infer_birth_year(chart: BaziChart) -> int:
        """Infer approximate birth year from year pillar.

        Uses 2000=庚辰 as reference. Returns the nearest matching year.
        """
        stem = chart.year_pillar.stem
        branch = chart.year_pillar.branch
        _STEMS = "甲乙丙丁戊己庚辛壬癸"
        _BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
        try:
            s_idx = _STEMS.index(stem)
            b_idx = _BRANCHES.index(branch)
        except ValueError:
            return 2000

        for offset in range(0, 61):
            for sign in [1, -1]:
                candidate = 2000 + sign * offset
                if (candidate - 4) % 10 == s_idx and (candidate - 4) % 12 == b_idx:
                    return candidate
        return 2000
