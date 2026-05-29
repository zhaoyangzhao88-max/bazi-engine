"""
Temporal state — frozen data models for temporal analysis.
===========================================================
DaYunPillar (大运), LiuNianPillar (流年), LiuYuePillar (流月),
and TemporalState (complete cognitive snapshot at a point in time).
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DaYunPillar:
    """A single 大运 (10-year luck cycle) pillar."""

    stem: str  # 天干
    branch: str  # 地支
    start_age: int  # age at which this 大运 begins
    end_age: int  # age at which this 大运 ends (exclusive)
    ten_god: str  # primary ten god of the stem vs day master
    direction: str  # "顺行" | "逆行"
    index: int  # 0-based index in the sequence

    def to_dict(self) -> dict:
        return {
            "stem": self.stem,
            "branch": self.branch,
            "start_age": self.start_age,
            "end_age": self.end_age,
            "ten_god": self.ten_god,
            "direction": self.direction,
            "index": self.index,
        }

    def to_text(self) -> str:
        return (
            f"大运{self.index + 1}: {self.stem}{self.branch} "
            f"({self.start_age}-{self.end_age}岁) {self.ten_god} [{self.direction}]"
        )


@dataclass(frozen=True)
class LiuNianPillar:
    """A single 流年 (annual pillar)."""

    stem: str
    branch: str
    year: int  # Gregorian year
    ten_god: str  # ten god of stem vs day master

    def to_dict(self) -> dict:
        return {
            "stem": self.stem,
            "branch": self.branch,
            "year": self.year,
            "ten_god": self.ten_god,
        }

    def to_text(self) -> str:
        return f"流年{self.year}: {self.stem}{self.branch} ({self.ten_god})"


@dataclass(frozen=True)
class LiuYuePillar:
    """A single 流月 (monthly pillar)."""

    stem: str
    branch: str
    year: int
    month: int  # 1-12
    ten_god: str

    def to_dict(self) -> dict:
        return {
            "stem": self.stem,
            "branch": self.branch,
            "year": self.year,
            "month": self.month,
            "ten_god": self.ten_god,
        }

    def to_text(self) -> str:
        return f"流月{self.year}.{self.month}: {self.stem}{self.branch} ({self.ten_god})"


@dataclass(frozen=True)
class TemporalState:
    """Frozen snapshot of complete state at one point in time.

    A 大运 is a long-term context field; a 流年 is a short-term perturbation.
    """

    year: int
    age: int = 0
    da_yun: DaYunPillar | None = None
    liu_nian: LiuNianPillar | None = None
    liu_yue: LiuYuePillar | None = None
    confidence_state: dict[str, float] = field(default_factory=dict)
    active_temporal_patterns: tuple[str, ...] = ()
    activated_rules: tuple[str, ...] = ()
    explanation: str = ""

    def to_dict(self) -> dict:
        return {
            "year": self.year,
            "age": self.age,
            "da_yun": self.da_yun.to_dict() if self.da_yun else None,
            "liu_nian": self.liu_nian.to_dict() if self.liu_nian else None,
            "liu_yue": self.liu_yue.to_dict() if self.liu_yue else None,
            "confidence_state": self.confidence_state,
            "active_temporal_patterns": list(self.active_temporal_patterns),
            "activated_rules": list(self.activated_rules),
            "explanation": self.explanation,
        }

    def to_text(self) -> str:
        lines = [f"═══ 时间认知状态: {self.year}年 ({self.age}岁) ═══", ""]

        if self.da_yun:
            lines.append(f"【大运】{self.da_yun.to_text()}")
        if self.liu_nian:
            lines.append(f"【流年】{self.liu_nian.to_text()}")
        if self.liu_yue:
            lines.append(f"【流月】{self.liu_yue.to_text()}")

        if self.active_temporal_patterns:
            lines.append(f"【时间模式】{', '.join(self.active_temporal_patterns)}")

        if self.activated_rules:
            lines.append(f"【已激活规则】{', '.join(self.activated_rules)}")

        if self.explanation:
            lines.append(f"\n{self.explanation}")

        return "\n".join(lines)
