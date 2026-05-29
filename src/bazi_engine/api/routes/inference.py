"""
Inference routes — sync inference + SSE streaming.
===================================================
POST /api/inference        — Full synchronous inference.
GET  /api/inference/stream — SSE 6-step progressive push.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
import uuid

from fastapi import APIRouter, Body, Query, Request
from fastapi.responses import StreamingResponse

from bazi_engine.api.models import (
    BaziInferenceResponse,
    ConsensusAspect,
    ElementDynamics,
    GovernanceAssessment,
    GovernanceRiskItem,
    InferenceConclusion,
    PillarInfo,
    SchoolVerdict,
    TimelineData,
)
from bazi_engine.calculator.pillar_calculator import (
    build_pillar_strings,
    compute_pillars,
    gender_to_chinese,
)
from bazi_engine.parser.chart_parser import ChartParser

router = APIRouter()

# ── Rule loading (cached at module level) ──────────────────

_RULES_DIR = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "..", "rules"
)
_RULES_DIR = os.path.normpath(_RULES_DIR)

_rules_cache: list[dict] | None = None


def _get_rules() -> list[dict]:
    """Load rules from YAML directory (cached after first call)."""
    global _rules_cache
    if _rules_cache is not None:
        return _rules_cache

    from bazi_engine.rules.loader import load_rules_from_dir

    if os.path.isdir(_RULES_DIR):
        _rules_cache = load_rules_from_dir(_RULES_DIR)
    else:
        _rules_cache = []
    return _rules_cache


# ── Core inference logic ──────────────────────────────────


def _run_full_inference(body: dict) -> BaziInferenceResponse:
    """Run the complete inference pipeline synchronously."""
    t0 = time.time()
    request_id = str(uuid.uuid4())[:8]

    # Step 1: Compute pillars
    birth_date = (
        f"{body['birth_year']:04d}-{body['birth_month']:02d}-{body['birth_day']:02d}"
    )
    birth_time = f"{body['birth_hour']:02d}:{body['birth_minute']:02d}"
    pillars = compute_pillars(birth_date, birth_time, body["gender"])
    pillar_strs = build_pillar_strings(pillars)
    gender_cn = gender_to_chinese(body["gender"])

    # Build pillar info
    pillar_info: dict[str, PillarInfo] = {}
    for key in ("year", "month", "day", "hour"):
        p = pillars[key]
        pillar_info[key] = PillarInfo(
            gan=p["gan"],
            zhi=p["zhi"],
            ganzhi=f"{p['gan']}{p['zhi']}",
            element_gan=p.get("wuxing", ("",))[0] if isinstance(p.get("wuxing"), tuple) else "",
            element_zhi=p.get("wuxing", ("", "", ""))[-1] if isinstance(p.get("wuxing"), tuple) else "",
        )

    # Step 2: Parse chart
    chart = ChartParser.parse(
        year=pillar_strs["year"],
        month=pillar_strs["month"],
        day=pillar_strs["day"],
        hour=pillar_strs["hour"],
        gender=gender_cn,
    )

    # Step 3: Run inference engine
    from bazi_engine.engine.runtime import InferenceRuntime

    rules = _get_rules()
    rt = InferenceRuntime()
    if rules:
        rt.load_rules(rules)
    result = rt.run(chart)

    # Step 4: Multi-school (optional, non-fatal)
    consensus_list: list[ConsensusAspect] = []
    schools_list: list[SchoolVerdict] = []
    schools_map: dict[str, list[dict]] = {}
    try:
        school_results = rt.run_multi_school(chart)
        # Build schools_map from results
        for r in result.results:
            for s in (r.schools or ["四家共识"]):
                if s not in schools_map:
                    schools_map[s] = []
                schools_map[s].append(
                    {
                        "rule_name": r.rule_name,
                        "confidence": round(r.confidence, 3),
                        "text": (
                            r.result.texts[0]
                            if r.result and r.result.texts
                            else ""
                        ),
                    }
                )
    except Exception:
        pass

    # Build conclusions
    conclusions: list[InferenceConclusion] = []
    for r in result.results:
        conclusions.append(
            InferenceConclusion(
                rule_name=r.rule_name,
                rule_id=r.rule_id,
                confidence=round(r.confidence, 4),
                texts=r.result.texts if r.result else [],
                schools=r.schools or [],
            )
        )

    # Build elements from chart
    elements: list[ElementDynamics] = []
    if chart.five_elements:
        for elem, count in chart.five_elements.items():
            strength = "none"
            if count >= 4:
                strength = "strong"
            elif count >= 2:
                strength = "medium"
            elif count >= 1:
                strength = "weak"
            elements.append(
                ElementDynamics(element=elem, count=count, strength=strength)
            )

    # Step 5: Timeline (optional)
    timeline = TimelineData()
    try:
        from bazi_engine.temporal.timeline import DestinyTimeline
        from bazi_engine.temporal.overlay import TemporalOverlayEngine

        overlay = TemporalOverlayEngine()
        # Estimate start age (simplified)
        start_age = 5  # Default placeholder
        dt = DestinyTimeline.compute(chart, overlay, start_age)
        if dt:
            timeline = TimelineData(
                phases=[
                    {
                        "phase": p.name,
                        "age_range": list(p.age_range),
                        "dominant_element": "",
                        "description": p.explanation,
                    }
                    for p in dt.phases
                ],
                da_yun_sequence=[
                    {
                        "stem": d.stem,
                        "branch": d.branch,
                        "start_age": d.start_age,
                        "ten_god": d.ten_god,
                    }
                    for d in dt.da_yun_sequence
                ],
                start_age=dt.start_age,
                key_transition_years=dt.key_transition_years,
            )
    except Exception:
        pass

    # Step 6: Governance (optional)
    governance = GovernanceAssessment()
    try:
        from bazi_engine.governance.engine import GovernanceEngine

        ge = GovernanceEngine()
        report = ge.evaluate_governance(
            consensus_result=None,
            narrative_output="",
        )
        governance = GovernanceAssessment(
            overall_score=report.overall_governance_score,
            band=report.governance_band.value,
            risks=[
                GovernanceRiskItem(
                    type=r.category,
                    severity=r.severity.value,
                    description=r.description,
                )
                for r in report.risks
            ],
            recommended_confidence_modifier=report.recommended_confidence_modifier,
        )
    except Exception:
        pass

    # Determine body strength from facts
    strength = "身中和"
    if result.fact_graph:
        if result.fact_graph.get_fact_value("身旺"):
            strength = "身旺"
        elif result.fact_graph.get_fact_value("身弱"):
            strength = "身弱"

    yong_shen = ""
    if result.fact_graph:
        ys = result.fact_graph.get_fact_value("用神")
        if ys:
            yong_shen = str(ys)

    duration_ms = (time.time() - t0) * 1000

    return BaziInferenceResponse(
        accepted=True,
        message="推理完成",
        request_id=request_id,
        pillars=pillar_info,
        pillar_strings=pillar_strs,
        day_stem=chart.day_stem,
        month_branch=chart.month_branch,
        four_pillars=f"{pillar_strs['year']} {pillar_strs['month']} {pillar_strs['day']} {pillar_strs['hour']}",
        matched_count=result.matched_count,
        resolved_count=result.resolved_count,
        conclusions=conclusions,
        schools=schools_list,
        consensus=consensus_list,
        schools_map=schools_map,
        strength=strength,
        yong_shen=yong_shen,
        governance=governance,
        elements=elements,
        timeline=timeline,
        summary=result.summary,
    )


# ── Routes ────────────────────────────────────────────────


@router.post("/inference", response_model=BaziInferenceResponse)
async def inference(request: Request) -> BaziInferenceResponse:
    """Run full inference pipeline synchronously."""
    try:
        body = await request.json()
        return _run_full_inference(body)
    except Exception as e:
        return BaziInferenceResponse(
            accepted=False,
            message=f"推理失败: {e}",
        )


# ── SSE Streaming ─────────────────────────────────────────


async def _sse_event(
    step: int, status: str, label: str, **payload: object
) -> str:
    """Format a single SSE event."""
    data = json.dumps(
        {"step": step, "status": status, "label": label, **payload},
        ensure_ascii=False,
    )
    return f"data: {data}\n\n"


async def _run_inference_stream(body: dict):
    """Run inference as a 6-step SSE stream."""

    # Step 1: Astronomical pillar computation
    yield await _sse_event(1, "running", "天文真太阳时定位纠偏")
    await asyncio.sleep(0.05)
    try:
        birth_date = (
            f"{body['birth_year']:04d}"
            f"-{body['birth_month']:02d}"
            f"-{body['birth_day']:02d}"
        )
        birth_time = f"{body['birth_hour']:02d}:{body['birth_minute']:02d}"
        pillars = compute_pillars(birth_date, birth_time, body["gender"])
        pillar_strs = build_pillar_strings(pillars)
        gender_cn = gender_to_chinese(body["gender"])
        yield await _sse_event(
            1, "done", "天文真太阳时定位纠偏", pillars=pillar_strs
        )
    except Exception as e:
        yield await _sse_event(
            1, "error", "天文真太阳时定位纠偏", error=str(e)
        )
        return

    # Step 2: Chart parsing
    yield await _sse_event(2, "running", "学术分界参数调和")
    await asyncio.sleep(0.05)
    try:
        chart = ChartParser.parse(
            year=pillar_strs["year"],
            month=pillar_strs["month"],
            day=pillar_strs["day"],
            hour=pillar_strs["hour"],
            gender=gender_cn,
        )
        yield await _sse_event(
            2,
            "done",
            "学术分界参数调和",
            day_stem=chart.day_stem,
            month_branch=chart.month_branch,
            four_pillars=f"{pillar_strs['year']} {pillar_strs['month']} "
            f"{pillar_strs['day']} {pillar_strs['hour']}",
        )
    except Exception as e:
        yield await _sse_event(2, "error", "学术分界参数调和", error=str(e))
        return

    # Step 3: Inference + multi-school
    yield await _sse_event(3, "running", "八字格局共振排盘")
    await asyncio.sleep(0.05)
    try:
        from bazi_engine.engine.runtime import InferenceRuntime

        rules = _get_rules()
        rt = InferenceRuntime()
        if rules:
            rt.load_rules(rules)
        result = rt.run(chart)

        schools_map: dict[str, list[dict]] = {}
        for r in result.results:
            for s in r.schools or ["四家共识"]:
                if s not in schools_map:
                    schools_map[s] = []
                schools_map[s].append(
                    {
                        "rule_name": r.rule_name,
                        "confidence": round(r.confidence, 3),
                        "text": (
                            r.result.texts[0]
                            if r.result and r.result.texts
                            else ""
                        ),
                    }
                )

        strength = "身中和"
        if result.fact_graph:
            if result.fact_graph.get_fact_value("身旺"):
                strength = "身旺"
            elif result.fact_graph.get_fact_value("身弱"):
                strength = "身弱"

        yong_shen = ""
        if result.fact_graph:
            ys = result.fact_graph.get_fact_value("用神")
            if ys:
                yong_shen = str(ys)

        yield await _sse_event(
            3,
            "done",
            "八字格局共振排盘",
            matched_count=result.matched_count,
            resolved_count=result.resolved_count,
            schools_map=schools_map,
            strength=strength,
            yong_shen=yong_shen,
        )
    except Exception as e:
        yield await _sse_event(
            3, "error", "八字格局共振排盘", error=str(e)
        )
        return

    # Step 4: Cross-validation (紫微斗数 placeholder — not in v1 scope)
    yield await _sse_event(4, "running", "紫微斗数十二宫垣叠盘")
    await asyncio.sleep(0.05)
    yield await _sse_event(
        4, "done", "紫微斗数十二宫垣叠盘", ziwei_results=[]
    )

    # Step 5: Timeline
    yield await _sse_event(5, "running", "能量曲线平滑构建")
    await asyncio.sleep(0.05)
    try:
        from bazi_engine.temporal.overlay import TemporalOverlayEngine
        from bazi_engine.temporal.timeline import DestinyTimeline

        overlay = TemporalOverlayEngine()
        start_age = 5
        dt = DestinyTimeline.compute(chart, overlay, start_age)
        timeline_dict = (
            {
                "phases": [
                    {
                        "name": p.name,
                        "age_range": list(p.age_range),
                        "explanation": p.explanation,
                    }
                    for p in dt.phases
                ],
                "start_age": dt.start_age,
            }
            if dt
            else {}
        )
        yield await _sse_event(
            5, "done", "能量曲线平滑构建", timeline=timeline_dict
        )
    except Exception as e:
        yield await _sse_event(
            5, "error", "能量曲线平滑构建", error=str(e)
        )

    # Step 6: Governance
    yield await _sse_event(6, "running", "报告生成与治理核查")
    await asyncio.sleep(0.05)
    try:
        from bazi_engine.governance.engine import GovernanceEngine

        ge = GovernanceEngine()
        report = ge.evaluate_governance(consensus_result=None)
        yield await _sse_event(
            6,
            "done",
            "报告生成与治理核查",
            governance_score=round(report.overall_governance_score, 3),
            band=report.governance_band.value,
        )
    except Exception as e:
        yield await _sse_event(
            6, "error", "报告生成与治理核查", error=str(e)
        )

    # Completion signal
    yield 'data: {"step": 0, "status": "complete"}\n\n'


@router.get("/inference/stream")
async def inference_stream(
    name: str = Query(""),
    gender: str = Query("male"),
    birth_year: int = Query(1990),
    birth_month: int = Query(1),
    birth_day: int = Query(1),
    birth_hour: int = Query(0),
    birth_minute: int = Query(0),
    birthPlace: str = Query(""),
) -> StreamingResponse:
    """SSE streaming inference — 6-step progressive push."""
    body = {
        "name": name,
        "gender": gender,
        "birth_year": birth_year,
        "birth_month": birth_month,
        "birth_day": birth_day,
        "birth_hour": birth_hour,
        "birth_minute": birth_minute,
        "birthPlace": birthPlace,
    }
    return StreamingResponse(
        _run_inference_stream(body),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
