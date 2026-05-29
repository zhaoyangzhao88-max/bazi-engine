"""
DeepSeek client — Empathetic narrative generation.
===================================================
Wraps the DeepSeek Chat API for generating empathetic Chinese
narratives from inference conclusions.

Supports both synchronous and streaming modes.
"""

from __future__ import annotations

import json
from typing import AsyncIterator

import httpx

_SYSTEM_PROMPT = """\
你是一位温暖而专业的命理咨询师。你的任务是将命理分析的技术性结论\
转化为富有同理心、鼓励性的人生建议。

原则：
1. 使用温和、支持性的语言
2. 避免绝对化的结论（如"必定"、"注定"）
3. 强调个人的能动性和选择权
4. 将挑战描述为成长的机会
5. 保持专业但不冷漠
6. 用简洁的中文段落输出
"""


class DeepSeekClient:
    """Client for the DeepSeek Chat API.

    Usage::

        client = DeepSeekClient(api_key="...", url="...")
        narrative = await client.generate_narrative(
            rule_name="正官格",
            conclusions=[{"text": "身旺用官", "confidence": 0.8}],
            chart_info={"day_stem": "甲"},
        )
    """

    def __init__(
        self,
        api_key: str,
        url: str = "https://api.deepseek.com/v1/chat/completions",
        model: str = "deepseek-chat",
        timeout: float = 60.0,
    ) -> None:
        self._api_key = api_key
        self._url = url
        self._model = model
        self._timeout = timeout

    def _build_messages(
        self,
        rule_name: str,
        conclusions: list[dict],
        chart_info: dict,
    ) -> list[dict]:
        """Build the chat messages for narrative generation."""
        user_content_parts = []

        if rule_name:
            user_content_parts.append(f"格局类型：{rule_name}")

        if conclusions:
            parts = []
            for c in conclusions[:10]:  # Cap at 10 conclusions
                text = c.get("text", c.get("result", ""))
                conf = c.get("confidence", "")
                if text:
                    parts.append(f"- {text}" + (f" (置信度: {conf})" if conf else ""))
            if parts:
                user_content_parts.append("推理结论：\n" + "\n".join(parts))

        if chart_info:
            info_str = json.dumps(chart_info, ensure_ascii=False, indent=2)
            user_content_parts.append(f"命盘信息：\n{info_str}")

        user_content = "\n\n".join(user_content_parts) if user_content_parts else "请根据命理分析给出温暖的人生建议。"

        return [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    async def generate_narrative(
        self,
        rule_name: str = "",
        conclusions: list[dict] | None = None,
        chart_info: dict | None = None,
    ) -> str:
        """Generate a complete narrative (non-streaming)."""
        messages = self._build_messages(
            rule_name, conclusions or [], chart_info or {}
        )

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(
                self._url,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._model,
                    "messages": messages,
                    "stream": False,
                    "temperature": 0.7,
                    "max_tokens": 2000,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        choices = data.get("choices", [])
        if choices:
            return choices[0].get("message", {}).get("content", "")
        return ""

    async def stream_narrative(
        self,
        rule_name: str = "",
        conclusions: list[dict] | None = None,
        chart_info: dict | None = None,
    ) -> AsyncIterator[str]:
        """Stream narrative generation chunk by chunk."""
        messages = self._build_messages(
            rule_name, conclusions or [], chart_info or {}
        )

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            async with client.stream(
                "POST",
                self._url,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._model,
                    "messages": messages,
                    "stream": True,
                    "temperature": 0.7,
                    "max_tokens": 2000,
                },
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    payload = line[6:]
                    if payload.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload)
                        delta = (
                            chunk.get("choices", [{}])[0]
                            .get("delta", {})
                            .get("content", "")
                        )
                        if delta:
                            yield delta
                    except (json.JSONDecodeError, IndexError, KeyError):
                        continue
