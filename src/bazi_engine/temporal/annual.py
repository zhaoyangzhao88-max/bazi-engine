"""
AnnualFlowGenerator — deterministic symbolic annual-flow sequence generator.
=============================================================================
Generates a sequence of AnnualFlow instances from birth-year + start-age.
Pure symbolic computation: ganzhi from sexagenary cycle, element from stem,
interaction type from consecutive-year element comparison.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from bazi_engine.constants import STEM_ELEMENT, WUXING_SHENG
from bazi_engine.temporal.overlay import TemporalOverlayEngine


# ── Models ──────────────────────────────────────────────────


@dataclass(frozen=True)
class AnnualFlow:
    """A single annual flow entry."""

    year: int
    ganzhi: str
    age: int
    dominant_element: str  # from stem
    interaction_type: str  # "resonance" | "support" | "pressure"
    confidence: float = 0.85
    summary: str = ""

    def to_dict(self) -> dict:
        return {
            "year": self.year,
            "ganzhi": self.ganzhi,
            "age": self.age,
            "dominant_element": self.dominant_element,
            "interaction_type": self.interaction_type,
            "confidence": self.confidence,
            "summary": self.summary,
        }


@dataclass(frozen=True)
class AnnualFlowSequence:
    """A sequence of annual flows."""

    sequence_id: str
    start_year: int
    end_year: int
    flows: list[AnnualFlow] = field(default_factory=list)
    generated_at: float = 0.0
    confidence: float = 0.85

    def to_dict(self) -> dict:
        return {
            "sequence_id": self.sequence_id,
            "start_year": self.start_year,
            "end_year": self.end_year,
            "flows": [f.to_dict() for f in self.flows],
            "confidence": self.confidence,
        }


# ── Summary map ─────────────────────────────────────────────

_SUMMARY_MAP: dict[tuple[str, str], str] = {
    ("木", "resonance"): "木气连贯，生长节奏持续",
    ("火", "resonance"): "火势延续，能量保持集中",
    ("土", "resonance"): "土气稳定，承载能力增强",
    ("金", "resonance"): "金气凝聚，结构趋于稳固",
    ("水", "resonance"): "水势相续，流动节奏平稳",
    ("木", "support"): "环境节奏偏向扩张与行动",
    ("火", "support"): "外部支持充足，能量得以释放",
    ("土", "support"): "资源协调需求提升",
    ("金", "support"): "结构压力开始增加",
    ("水", "support"): "适应性需求提升",
    ("木", "pressure"): "生长阻力增加，需调整节奏",
    ("火", "pressure"): "热度受制，需重新分配精力",
    ("土", "pressure"): "承载压力增加，稳定性受考验",
    ("金", "pressure"): "刚性约束增强，灵活性需求上升",
    ("水", "pressure"): "流动受阻，需寻找新路径",
}


# ── Generator ───────────────────────────────────────────────


class AnnualFlowGenerator:
    """Deterministic generator of annual-flow sequences.

    Pure symbolic computation. No chart context required at this layer.
    """

    DEFAULT_COUNT = 12
    BASE_CONFIDENCE = 0.85

    def generate(
        self,
        birth_year: int,
        start_age: int,
        count: int = DEFAULT_COUNT,
    ) -> AnnualFlowSequence:
        """Generate a sequence of annual flows.

        Args:
            birth_year: Gregorian birth year.
            start_age: Age at which to start the sequence.
            count: Number of consecutive years to generate (default 12).

        Returns:
            AnnualFlowSequence with count entries.
        """
        start_year = birth_year + start_age
        end_year = start_year + count - 1
        flows: list[AnnualFlow] = []
        prev_element: str | None = None

        for i in range(count):
            year = start_year + i
            age = start_age + i

            # Sexagenary pair from Gregorian year
            stem, branch = TemporalOverlayEngine.sexagenary_of_year(year)
            ganzhi = f"{stem}{branch}"

            # Dominant element from stem
            dominant_element = STEM_ELEMENT.get(stem, "")

            # Interaction type: compare element with previous year
            if i == 0 or prev_element is None:
                interaction_type = "resonance"
            else:
                interaction_type = _compute_interaction_type(
                    dominant_element, prev_element
                )

            # Neutral cognitive summary
            summary = _generate_summary(dominant_element, interaction_type)

            flows.append(
                AnnualFlow(
                    year=year,
                    ganzhi=ganzhi,
                    age=age,
                    dominant_element=dominant_element,
                    interaction_type=interaction_type,
                    confidence=self.BASE_CONFIDENCE,
                    summary=summary,
                )
            )

            prev_element = dominant_element

        return AnnualFlowSequence(
            sequence_id=f"af-{birth_year}-{start_age}",
            start_year=start_year,
            end_year=end_year,
            flows=flows,
            generated_at=time.time(),
            confidence=self.BASE_CONFIDENCE,
        )


# ── Helpers ─────────────────────────────────────────────────


def _compute_interaction_type(current: str, previous: str) -> str:
    """Determine the interaction type between two consecutive year elements.

    Returns:
        "resonance" — same element
        "support"   — generating relationship (either direction)
        "pressure"  — restraining/overcoming relationship
    """
    if current == previous:
        return "resonance"
    # Generating relationship: current → previous OR previous → current
    if WUXING_SHENG.get(current) == previous or WUXING_SHENG.get(previous) == current:
        return "support"
    return "pressure"


def _generate_summary(element: str, interaction: str) -> str:
    """Return a neutral cognitive summary for an (element, interaction) pair."""
    return _SUMMARY_MAP.get(
        (element, interaction),
        "环境能量处于动态调整期",
    )
