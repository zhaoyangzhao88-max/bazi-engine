"""
API models — Pydantic request/response schemas for the unified API.
====================================================================
All models use ``camelCase`` aliases for frontend compatibility.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


# ── Requests ──────────────────────────────────────────────


class BaziIntakeRequest(BaseModel):
    """Birth data intake form from the frontend."""

    name: str = Field(..., description="用户姓名")
    gender: str = Field(..., pattern=r"^(male|female)$", description="性别")
    birth_year: int = Field(..., ge=1900, le=2100, description="出生年")
    birth_month: int = Field(..., ge=1, le=12, description="出生月")
    birth_day: int = Field(..., ge=1, le=31, description="出生日")
    birth_hour: int = Field(..., ge=0, le=23, description="出生时")
    birth_minute: int = Field(..., ge=0, le=59, description="出生分")
    birth_place: str = Field("", alias="birthPlace", description="出生城市")


class DeepSeekAnalyzeRequest(BaseModel):
    """Request to generate a DeepSeek empathetic narrative."""

    rule_name: str = ""
    conclusions: list[dict] = Field(default_factory=list)
    chart_info: dict = Field(default_factory=dict)


# ── Response sub-models ──────────────────────────────────


class PillarInfo(BaseModel):
    """A single pillar with gan/zhi and element info."""

    gan: str
    zhi: str
    ganzhi: str
    element_gan: str = ""
    element_zhi: str = ""


class InferenceConclusion(BaseModel):
    """A single inference conclusion from the engine."""

    rule_name: str = ""
    rule_id: str = ""
    confidence: float = 0.5
    texts: list[str] = Field(default_factory=list)
    schools: list[str] = Field(default_factory=list)
    description: str = ""
    aspect: str = ""


class SchoolVerdict(BaseModel):
    """One school's verdict on the chart."""

    school: str
    display_name: str = ""
    body_strength: str = ""
    pattern_type: str = ""
    climate_needed: bool = False


class ConsensusAspect(BaseModel):
    """Cross-school agreement on a specific aspect."""

    aspect: str
    agreement: str = ""
    confidence: float = 0.0
    conclusions: list[dict] = Field(default_factory=list)


class GovernanceRiskItem(BaseModel):
    """A single governance risk."""

    type: str = ""
    severity: str = "low"
    description: str = ""


class GovernanceAssessment(BaseModel):
    """Overall governance assessment."""

    overall_score: float = 1.0
    band: str = "healthy"
    risks: list[GovernanceRiskItem] = Field(default_factory=list)
    boundary_violations: list[str] = Field(default_factory=list)
    recommended_confidence_modifier: float = 0.0


class ElementDynamics(BaseModel):
    """Five-element analysis for one element."""

    element: str
    count: int = 0
    strength: str = "medium"


class LifePhaseInfo(BaseModel):
    """A temporal life phase."""

    phase: str = ""
    age_range: list[int] = Field(default_factory=lambda: [0, 100])
    dominant_element: str = ""
    description: str = ""


class TimelineData(BaseModel):
    """Destiny timeline for visualization."""

    phases: list[LifePhaseInfo] = Field(default_factory=list)
    da_yun_sequence: list[dict] = Field(default_factory=list)
    start_age: int = 0
    key_transition_years: list[int] = Field(default_factory=list)


# ── Main response ─────────────────────────────────────────


class BaziInferenceResponse(BaseModel):
    """Full inference response (sync endpoint)."""

    accepted: bool = True
    message: str = ""
    request_id: str = ""

    # Pillars
    pillars: dict[str, PillarInfo] = Field(default_factory=dict)
    pillar_strings: dict[str, str] = Field(default_factory=dict)

    # Chart
    day_stem: str = ""
    month_branch: str = ""
    four_pillars: str = ""

    # Inference
    matched_count: int = 0
    resolved_count: int = 0
    conclusions: list[InferenceConclusion] = Field(default_factory=list)

    # Schools
    schools: list[SchoolVerdict] = Field(default_factory=list)
    consensus: list[ConsensusAspect] = Field(default_factory=list)
    schools_map: dict[str, list[dict]] = Field(default_factory=dict)

    # Body strength
    strength: str = ""
    yong_shen: str = ""

    # Governance
    governance: GovernanceAssessment = Field(default_factory=GovernanceAssessment)

    # Elements
    elements: list[ElementDynamics] = Field(default_factory=list)

    # Timeline
    timeline: TimelineData = Field(default_factory=TimelineData)

    # Summary
    summary: str = ""


# ── SSE step event ────────────────────────────────────────


class SSEStepEvent(BaseModel):
    """A single SSE step event pushed to the frontend."""

    step: int
    status: str  # "running" | "done" | "error" | "complete"
    label: str = ""
    error: str = ""
    # All other fields are dynamic payload
    payload: dict[str, Any] = Field(default_factory=dict)
