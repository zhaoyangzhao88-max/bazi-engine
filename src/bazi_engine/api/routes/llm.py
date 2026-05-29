"""
LLM route — DeepSeek empathetic narrative generation.
=====================================================
POST /api/llm/analyze — Generate an empathetic narrative via DeepSeek.
"""

from __future__ import annotations

import json
import os

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from bazi_engine.api.models import DeepSeekAnalyzeRequest

router = APIRouter(prefix="/llm")

# DeepSeek configuration
_DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"


def _get_api_key() -> str:
    """Get DeepSeek API key from environment."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    return os.getenv("DEEPSEEK_API_KEY", "")


@router.post("/analyze")
async def analyze(body: DeepSeekAnalyzeRequest) -> dict:
    """Generate an empathetic narrative from inference conclusions.

    Returns the narrative text. If the API key is not configured,
    returns a graceful fallback message.
    """
    api_key = _get_api_key()
    if not api_key:
        return {
            "status": "skipped",
            "message": "DeepSeek API key not configured",
            "narrative": "",
        }

    try:
        from bazi_engine.llm.deepseek import DeepSeekClient

        client = DeepSeekClient(api_key=api_key, url=_DEEPSEEK_URL)
        narrative = await client.generate_narrative(
            rule_name=body.rule_name,
            conclusions=body.conclusions,
            chart_info=body.chart_info,
        )
        return {
            "status": "ok",
            "message": "生成完成",
            "narrative": narrative,
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"DeepSeek 调用失败: {e}",
            "narrative": "",
        }


@router.get("/analyze/stream")
async def analyze_stream(
    rule_name: str = "",
    conclusions: str = "[]",
    chart_info: str = "{}",
) -> StreamingResponse:
    """Stream a DeepSeek empathetic narrative via SSE.

    Conclusions and chart_info are passed as JSON-encoded query params.
    """
    api_key = _get_api_key()

    try:
        conclusions_list = json.loads(conclusions)
    except (json.JSONDecodeError, TypeError):
        conclusions_list = []

    try:
        chart_dict = json.loads(chart_info)
    except (json.JSONDecodeError, TypeError):
        chart_dict = {}

    async def _stream():
        if not api_key:
            data = json.dumps(
                {"status": "skipped", "text": "API key not configured"},
                ensure_ascii=False,
            )
            yield f"data: {data}\n\n"
            yield 'data: {"status": "complete"}\n\n'
            return

        try:
            from bazi_engine.llm.deepseek import DeepSeekClient

            client = DeepSeekClient(api_key=api_key, url=_DEEPSEEK_URL)
            async for chunk in client.stream_narrative(
                rule_name=rule_name,
                conclusions=conclusions_list,
                chart_info=chart_dict,
            ):
                data = json.dumps(
                    {"status": "streaming", "text": chunk},
                    ensure_ascii=False,
                )
                yield f"data: {data}\n\n"
            yield 'data: {"status": "complete"}\n\n'
        except Exception as e:
            data = json.dumps(
                {"status": "error", "text": str(e)}, ensure_ascii=False
            )
            yield f"data: {data}\n\n"

    return StreamingResponse(
        _stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
