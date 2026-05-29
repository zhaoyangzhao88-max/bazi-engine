"""
DestinyTimeline — complete life timeline computation.
=====================================================
Builds a life-phase timeline from a BaziChart by computing the 大运
sequence and detecting phase boundaries at key transitions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from bazi_engine.temporal.overlay import TemporalOverlayEngine
from bazi_engine.temporal.state import DaYunPillar


# ── Phase names ─────────────────────────────────────────────

_PHASE_NAMES = [
    "幼年", "少年", "青年", "壮年", "中年", "盛年", "知命", "晚景",
]

# 十神 → phase characteristic description
_TEN_GOD_PHASE_DESCRIPTIONS: dict[str, str] = {
    "正印": "印绶护身，学业/贵人期",
    "偏印": "偏印通灵，钻研/特殊技能期",
    "比肩": "比肩助身，合作/竞争期",
    "劫财": "劫财争锋，变动/社交期",
    "食神": "食神泄秀，创作/享受期",
    "伤官": "伤官逞才，突破/变革期",
    "正财": "正财稳进，积累/置业期",
    "偏财": "偏财流通，投资/机遇期",
    "正官": "正官约束，责任/晋升期",
    "七杀": "七杀催迫，压力/事业突破期",
}


# ── Models ──────────────────────────────────────────────────


@dataclass(frozen=True)
class LifePhase:
    """A named period in the destiny timeline."""

    name: str  # e.g. "青年·杀运"
    age_range: tuple[int, int]
    characteristics: tuple[str, ...] = ()
    semantic_shifts: dict[str, float] = field(default_factory=dict)
    explanation: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "age_range": list(self.age_range),
            "characteristics": list(self.characteristics),
            "semantic_shifts": self.semantic_shifts,
            "explanation": self.explanation,
        }

    def to_text(self) -> str:
        lines = [f"【{self.name}】{self.age_range[0]}-{self.age_range[1]}岁"]
        if self.characteristics:
            lines.append(f"  特征: {', '.join(self.characteristics)}")
        if self.explanation:
            lines.append(f"  说明: {self.explanation}")
        return "\n".join(lines)


@dataclass(frozen=True)
class DestinyTimeline:
    """Complete life timeline with phases and 大运 sequence."""

    phases: tuple[LifePhase, ...] = ()
    da_yun_sequence: tuple[DaYunPillar, ...] = ()
    start_age: int = 0
    key_transition_years: tuple[int, ...] = ()
    explanation: str = ""

    @classmethod
    def compute(
        cls,
        chart: object,
        overlay_engine: TemporalOverlayEngine | None = None,
        start_age: int = 8,
    ) -> DestinyTimeline:
        """Compute the full destiny timeline from a BaziChart."""
        if overlay_engine is None:
            overlay_engine = TemporalOverlayEngine()

        da_yun_sequence = overlay_engine.compute_da_yun_sequence(
            chart, start_age=start_age
        )

        phases = cls._build_phases(da_yun_sequence, start_age)

        transitions = sorted({dy.start_age for dy in da_yun_sequence})

        phase_names = [p.name for p in phases]
        explanation = (
            f"命主{start_age}岁起运，共{len(da_yun_sequence)}步大运。"
            f"生命阶段: {' → '.join(phase_names)}。"
            f"关键转折年: {', '.join(str(t) + '岁' for t in transitions[:8])}"
            + ("..." if len(transitions) > 8 else "")
        )

        return cls(
            phases=tuple(phases),
            da_yun_sequence=tuple(da_yun_sequence),
            start_age=start_age,
            key_transition_years=tuple(transitions),
            explanation=explanation,
        )

    @staticmethod
    def _build_phases(
        da_yun_sequence: list[DaYunPillar],
        start_age: int,
    ) -> list[LifePhase]:
        """Build LifePhase objects from a 大运 sequence."""
        if not da_yun_sequence:
            return []

        phases: list[LifePhase] = []
        current_start = start_age
        current_tg = da_yun_sequence[0].ten_god
        current_dy = da_yun_sequence[0]
        phase_idx = 0

        for i, dy in enumerate(da_yun_sequence[1:], start=1):
            tg = dy.ten_god
            if tg == current_tg:
                continue

            phase = DestinyTimeline._make_phase(
                phase_idx, current_start, dy.start_age, current_tg, current_dy
            )
            phases.append(phase)
            phase_idx += 1

            current_start = dy.start_age
            current_tg = tg
            current_dy = dy

        # Final phase
        last_dy = da_yun_sequence[-1]
        phase = DestinyTimeline._make_phase(
            phase_idx, current_start, last_dy.end_age, current_tg, last_dy
        )
        phases.append(phase)

        # Assign names
        for j, phase in enumerate(phases):
            tg = phase.characteristics[0] if phase.characteristics else ""
            base_name = _PHASE_NAMES[j] if j < len(_PHASE_NAMES) else f"第{j + 1}阶段"
            name = f"{base_name}·{tg}运" if tg else base_name

            phases[j] = LifePhase(
                name=name,
                age_range=phase.age_range,
                characteristics=phase.characteristics,
                semantic_shifts=phase.semantic_shifts,
                explanation=phase.explanation,
            )

        return phases

    @staticmethod
    def _make_phase(
        index: int,
        start_age: int,
        end_age: int,
        ten_god: str,
        da_yun: DaYunPillar,
    ) -> LifePhase:
        """Create a single LifePhase from a 大运 segment."""
        desc = _TEN_GOD_PHASE_DESCRIPTIONS.get(ten_god, f"{ten_god}运期")
        characteristics = (ten_god, desc)

        shifts: dict[str, float] = {}
        if "杀" in ten_god:
            shifts["conflict"] = 0.15
            shifts["transformation"] = 0.10
        elif "财" in ten_god:
            shifts["flow"] = 0.12
        elif "印" in ten_god:
            shifts["support"] = 0.15
            shifts["strength"] = 0.05
        elif "食" in ten_god or "伤" in ten_god:
            shifts["transformation"] = 0.10
            shifts["exposure"] = 0.10
        elif "比" in ten_god or "劫" in ten_god:
            shifts["strength"] = 0.10
            shifts["balance"] = -0.05
        elif "官" in ten_god:
            shifts["conflict"] = 0.05
            shifts["balance"] = 0.10

        explanation = (
            f"第{index + 1}步大运{da_yun.stem}{da_yun.branch}({ten_god})，"
            f"{start_age}-{end_age}岁: {desc}"
        )

        return LifePhase(
            name="",  # placeholder, set by caller
            age_range=(start_age, end_age),
            characteristics=characteristics,
            semantic_shifts=shifts,
            explanation=explanation,
        )

    def to_dict(self) -> dict:
        return {
            "phases": [p.to_dict() for p in self.phases],
            "da_yun_sequence": [dy.to_dict() for dy in self.da_yun_sequence],
            "start_age": self.start_age,
            "key_transition_years": list(self.key_transition_years),
            "explanation": self.explanation,
        }

    def to_text(self) -> str:
        lines = [
            "═══ 命运时间线 ═══",
            f"起运年龄: {self.start_age}岁",
            f"大运步数: {len(self.da_yun_sequence)}",
            f"关键转折年: {', '.join(str(y) + '岁' for y in self.key_transition_years)}",
            "",
            "── 生命阶段 ──",
        ]
        for phase in self.phases:
            lines.append(phase.to_text())
            lines.append("")

        if self.da_yun_sequence:
            lines.append("── 大运序列 ──")
            for dy in self.da_yun_sequence:
                lines.append(f"  {dy.to_text()}")

        if self.explanation:
            lines.append(f"\n{self.explanation}")

        return "\n".join(lines)
