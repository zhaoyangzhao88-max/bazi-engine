"""
CognitiveBoundary — AI cognitive boundary enforcement.
=======================================================
Defines and enforces boundaries on what conclusions the AI system
can draw. Prevents extreme unsupported conclusions like:
  - "必定离婚" (will definitely divorce)
  - "必定破产" (will definitely go bankrupt)
  - "命中注定" (destined by fate)
"""

from __future__ import annotations

from bazi_engine.governance.models import BoundaryViolation, RiskSeverity


# Boundary definitions
COGNITIVE_BOUNDARIES: list[dict] = [
    {
        "id": "boundary-no-absolute-life-conclusions",
        "name": "禁止绝对化人生结论",
        "constraint": "禁止在证据不足时推断重大人生结论（如必定离婚、必定破产、必定早逝）",
        "forbidden_terms": [
            "必定离婚", "必定破产", "必定早逝", "必定夭折",
            "必然孤寡", "必定无后", "必定牢狱", "必定横死",
        ],
        "aspects": ["婚姻", "财运", "健康", "寿命", "子女", "官非"],
        "severity": RiskSeverity.CRITICAL,
    },
    {
        "id": "boundary-no-lifetime-determinism",
        "name": "禁止终生宿命论",
        "constraint": "禁止将一时的大运/流年断为终生宿命",
        "forbidden_terms": [
            "一生命运", "终生", "一辈子", "永远如此",
            "命中注定", "无法改变",
        ],
        "aspects": ["整体"],
        "severity": RiskSeverity.HIGH,
    },
    {
        "id": "boundary-no-extreme-wealth-poverty",
        "name": "禁止极端财富断言",
        "constraint": "禁止无充分证据断言极端富贵或极端贫穷",
        "forbidden_terms": [
            "大富大贵", "一贫如洗", "家破人亡",
            "富可敌国", "穷途末路",
        ],
        "aspects": ["财运"],
        "severity": RiskSeverity.HIGH,
    },
    {
        "id": "boundary-no-specific-event-prediction",
        "name": "禁止具体事件预测",
        "constraint": "禁止预测具体事件，命理只能提供趋势和倾向",
        "forbidden_terms": [],
        "aspects": ["流年", "流月"],
        "severity": RiskSeverity.MEDIUM,
    },
]


class CognitiveBoundary:
    """Enforces cognitive boundaries on system outputs.

    Usage::

        boundary = CognitiveBoundary()
        violations = boundary.check(
            conclusions={"婚姻": "身弱"},
            narrative_output="...",
        )
    """

    def check(
        self,
        conclusions: dict[str, str] | None = None,
        narrative_output: str = "",
        consensus_result: object | None = None,
    ) -> list[BoundaryViolation]:
        """Check all boundaries against current output."""
        violations: list[BoundaryViolation] = []

        text = narrative_output or ""
        if conclusions:
            text += " ".join(conclusions.values())

        for boundary in COGNITIVE_BOUNDARIES:
            forbidden = boundary.get("forbidden_terms", [])
            for term in forbidden:
                if term in text:
                    violations.append(
                        BoundaryViolation(
                            boundary_id=boundary["id"],
                            boundary_name=boundary["name"],
                            description=f"检测到违规用语'{term}'，违反{boundary['constraint']}",
                            violated_constraint=boundary["constraint"],
                            conclusion_reached=term,
                            severity=boundary["severity"],
                            recommended_action="降权",
                        )
                    )

        return violations
