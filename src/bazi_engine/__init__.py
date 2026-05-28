"""BaZi Engine — 八字推理引擎.

A production-grade BaZi inference engine with four-school voting consensus,
temporal analysis, and governance guards.

Usage::

    from bazi_engine import ChartParser, InferenceRuntime

    chart = ChartParser.parse("甲子", "丙寅", "戊午", "壬戌", "男")
    rt = InferenceRuntime()
    rt.load_rules_from_dir("rules/")
    result = rt.run(chart)
"""

__version__ = "1.0.0"
