"""
FactCompiler — Four-Stage Fact Compilation Pipeline
=====================================================
Transforms a BaziChart into a frozen, validated FactGraph.

Stages:
  1. Raw Fact Extraction  — BaziChart → RAW BaseFacts
  2. Structural Compilation — counts, roots, element power, scores
  3. Derived Fact Compilation — per-school: 身旺弱, 调候, 格局
  4. Meta Fact Compilation  — overrides, priorities, cross-school consensus
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bazi_engine.constants import ALL_SCHOOLS, STEM_ELEMENT, BRANCH_ELEMENT
from bazi_engine.facts.fact_graph import FactGraph
from bazi_engine.facts.fact_tables import (
    BRANCH_PRIMARY_STEM,
    YANG_STEMS,
    get_ten_god,
)
from bazi_engine.models.chart import BaziChart
from bazi_engine.models.fact import BaseFact, FactSource, FactType


class FactCompiler:
    """Four-stage compiler: BaziChart → frozen FactGraph."""

    def __init__(self) -> None:
        self._graph: FactGraph | None = None
        self._chart: BaziChart | None = None
        self._timestamp: str = ""
        self._schools_enabled: list[str] = list(ALL_SCHOOLS)

    def compile(self, chart: BaziChart, schools: list[str] | None = None) -> FactGraph:
        """Compile a BaziChart into a frozen FactGraph."""
        if schools is not None:
            self._schools_enabled = schools
        self._chart = chart
        self._timestamp = datetime.now(timezone.utc).isoformat()
        self._graph = FactGraph(
            name=f"chart_{chart.day_stem}{chart.day_branch}_{chart.month_branch}月"
        )
        self._stage1_extract_raw()
        self._stage2_compile_structural()
        self._stage3_derive_per_school()
        self._stage4_compile_meta()
        if not self._graph.is_valid():
            raise ValueError("FactGraph validation failed: cycle detected")
        return self._graph

    # ── Helpers ─────────────────────────────────────────────

    def _add(
        self,
        fact_id: str,
        symbol: str,
        ftype: FactType,
        value: Any,
        source: FactSource = FactSource.RAW,
        deps: tuple[str, ...] | None = None,
        school: str | None = None,
        explanation: str = "",
        confidence: float = 1.0,
    ) -> BaseFact:
        """Add a fact to the graph."""
        if deps is None:
            deps = ()
        fact = BaseFact(
            id=fact_id,
            canonical_symbol=symbol,
            fact_type=ftype,
            value=value,
            confidence=confidence,
            source=source,
            derived_from=deps,
            school_namespace=school,
            explanation=explanation,
            metadata={"compiled_at": self._timestamp},
        )
        self._graph.add_fact(fact)  # type: ignore[union-attr]
        return fact

    # ═══════════════════════════════════════════════════════════
    # Stage 1: Raw Fact Extraction
    # ═══════════════════════════════════════════════════════════

    def _stage1_extract_raw(self) -> None:
        c = self._chart
        assert c is not None

        # Pillars
        for pos, pillar in [("year", c.year_pillar), ("month", c.month_pillar),
                             ("day", c.day_pillar), ("hour", c.hour_pillar)]:
            self._add(f"fact.{pos}_stem", f"{pos}干", FactType.ENUM, pillar.stem,
                      explanation=f"{pos}柱天干")
            self._add(f"fact.{pos}_branch", f"{pos}支", FactType.ENUM, pillar.branch,
                      explanation=f"{pos}柱地支")

        # Day stem/branch, month branch
        self._add("fact.day_stem", "日主", FactType.ENUM, c.day_stem)
        self._add("fact.day_branch", "日支", FactType.ENUM, c.day_branch)
        self._add("fact.month_branch", "月令", FactType.ENUM, c.month_branch)

        # Yin-yang
        yin_yang = "阳" if c.day_stem in YANG_STEMS else "阴"
        self._add("fact.day_yin_yang", "日干阴阳", FactType.ENUM, yin_yang)

        # Gender
        self._add("fact.gender", "性别", FactType.ENUM, c.gender)

        # Ten-god counts
        for name in ["比肩", "劫财", "食神", "伤官", "正财", "偏财",
                      "正官", "七杀", "正印", "偏印"]:
            self._add(f"fact.{name}", name, FactType.SCALAR, c.ten_god_count(name),
                      explanation=f"{name} count")

        # Five-element counts
        for elem in "木火土金水":
            self._add(f"fact.element_{elem}", elem, FactType.SCALAR, c.element_count(elem))

        # Five-element vector
        elem_vec = {e: c.element_count(e) for e in "木火土金水"}
        self._add("fact.five_element_vector", "五行力量", FactType.VECTOR, elem_vec)

        # Hidden stems weights
        qi_weights = {"本气": 1.0, "中气": 0.6, "余气": 0.3}
        for pos, pillar in [("year", c.year_pillar), ("month", c.month_pillar),
                             ("day", c.day_pillar), ("hour", c.hour_pillar)]:
            hd = c.hidden_stems_detail.get(pillar.branch, [])
            hd_vec = {s: qi_weights.get(q, 0.5) for s, q in hd} if hd else {}
            self._add(f"fact.{pos}_hidden_stems", f"{pos}支藏干", FactType.VECTOR, hd_vec)

        # Month primary stem → pattern god candidate
        month_primary = BRANCH_PRIMARY_STEM.get(c.month_branch, "")
        pattern_god = get_ten_god(c.day_stem, month_primary) if month_primary else ""
        self._add("fact.month_primary_stem", "月令本气", FactType.ENUM, month_primary)
        self._add("fact.pattern_god_raw", "格神候选", FactType.ENUM, pattern_god,
                  explanation=f"月令本气{month_primary}对日主{c.day_stem} → {pattern_god}")

        # Gods (神煞)
        for god_name in c.gods:
            self._add(f"fact.shensha_{god_name}", god_name, FactType.BOOLEAN, True)

    # ═══════════════════════════════════════════════════════════
    # Stage 2: Structural Compilation
    # ═══════════════════════════════════════════════════════════

    def _stage2_compile_structural(self) -> None:
        c = self._chart
        assert c is not None and self._graph is not None

        # Composite ten-god counts
        composites = {
            "官杀": ("正官", "七杀"), "比劫": ("比肩", "劫财"),
            "印星": ("正印", "偏印"), "食伤": ("食神", "伤官"),
            "财星": ("正财", "偏财"),
        }
        for comp, (a, b) in composites.items():
            val = c.ten_god_count(a) + c.ten_god_count(b)
            self._add(f"fact.{comp}", comp, FactType.SCALAR, val,
                      source=FactSource.COMPILED, deps=(f"fact.{a}", f"fact.{b}"))

        # Threshold facts
        for name in ["官杀", "比劫", "印星", "财星"]:
            val = self._graph[f"fact.{name}"].value
            dep = f"fact.{name}"
            for thresh, suffix in [(0, "=0"), (1, "≥1"), (2, "≥2"), (3, "≥3")]:
                self._add(f"fact.{name}{suffix}", f"{name}{suffix}", FactType.BOOLEAN,
                          val == thresh if "=" in suffix else val >= thresh,
                          source=FactSource.COMPILED, deps=(dep,))

        for name in ["七杀", "食神", "伤官", "正官"]:
            val = c.ten_god_count(name)
            self._add(f"fact.{name}≥1", f"{name}≥1", FactType.BOOLEAN, val >= 1,
                      source=FactSource.COMPILED, deps=(f"fact.{name}",))

        self._add("fact.伤官数", "伤官数", FactType.SCALAR, c.ten_god_count("伤官"),
                  source=FactSource.COMPILED)

        # Strength score
        score, evidence = self._compute_strength(c)
        self._add("fact.strength_score", "身旺得分", FactType.SCALAR, score,
                  source=FactSource.COMPILED, confidence=0.85,
                  explanation="; ".join(evidence))

        # Strongest element
        elements = list("木火土金水")
        max_elem = max(elements, key=lambda e: c.element_count(e))
        max_count = c.element_count(max_elem)
        total = sum(c.element_count(e) for e in elements) or 1
        self._add("fact.strongest_element", "最强五行", FactType.ENUM, max_elem,
                  source=FactSource.COMPILED,
                  deps=tuple(f"fact.element_{e}" for e in elements))
        self._add("fact.element_imbalance", "五行偏枯", FactType.BOOLEAN,
                  max_count / total > 0.5, source=FactSource.COMPILED,
                  deps=("fact.strongest_element",))

        # Missing elements
        missing = [e for e in elements if c.element_count(e) == 0]
        self._add("fact.missing_elements", "五行缺", FactType.ENUM,
                  ",".join(missing) if missing else "无", source=FactSource.COMPILED)

        # Root count
        root_count = c.count_roots_for(c.day_stem)
        self._add("fact.root_count", "通根数", FactType.SCALAR, root_count,
                  source=FactSource.COMPILED)

        # Season support
        is_supported = c.is_order_supporting()
        self._add("fact.season_support", "得月令", FactType.BOOLEAN, is_supported,
                  source=FactSource.COMPILED)

        # Ally count
        day_elem = STEM_ELEMENT.get(c.day_stem, "")
        ally_count = sum(
            1 for p in c.all_pillars
            if p.stem != c.day_stem and STEM_ELEMENT.get(p.stem) == day_elem
        )
        self._add("fact.ally_count", "党众数", FactType.SCALAR, ally_count,
                  source=FactSource.COMPILED)

    # ═══════════════════════════════════════════════════════════
    # Stage 3: Derived Facts (per-school)
    # ═══════════════════════════════════════════════════════════

    def _stage3_derive_per_school(self) -> None:
        assert self._graph is not None
        c = self._chart
        assert c is not None

        self._derive_consensus_body_strength()
        for school in self._schools_enabled:
            self._derive_school_body_strength(school)
        self._derive_climate(c)
        self._derive_composite_facts()
        self._derive_pattern_facts(c)
        for school in self._schools_enabled:
            self._derive_school_pattern(school)

    def _derive_consensus_body_strength(self) -> None:
        g = self._graph
        assert g is not None
        score = g["fact.strength_score"].value

        if score >= 3.0:
            self._add("fact.body_strong", "身旺", FactType.BOOLEAN, True,
                      source=FactSource.DERIVED, confidence=0.80,
                      deps=("fact.strength_score",))
            self._add("fact.body_weak", "身弱", FactType.BOOLEAN, False,
                      source=FactSource.DERIVED, confidence=0.80,
                      deps=("fact.strength_score",))
        elif score <= 1.5:
            self._add("fact.body_strong", "身旺", FactType.BOOLEAN, False,
                      source=FactSource.DERIVED, confidence=0.80,
                      deps=("fact.strength_score",))
            self._add("fact.body_weak", "身弱", FactType.BOOLEAN, True,
                      source=FactSource.DERIVED, confidence=0.80,
                      deps=("fact.strength_score",))
        else:
            self._add("fact.body_balanced", "身中和", FactType.BOOLEAN, True,
                      source=FactSource.DERIVED, confidence=0.60,
                      deps=("fact.strength_score",))

        # Gradient level
        if score <= 0.5:
            level = "极弱"
        elif score <= 1.5:
            level = "偏弱"
        elif score < 3.0:
            level = "中和"
        elif score < 5.0:
            level = "偏旺"
        elif score < 7.0:
            level = "旺"
        else:
            level = "极旺"
        self._add("fact.strength_level", "身强弱等级", FactType.ENUM, level,
                  source=FactSource.DERIVED, confidence=0.70,
                  deps=("fact.strength_score",))

    def _derive_school_body_strength(self, school: str) -> None:
        g = self._graph
        assert g is not None
        score = g["fact.strength_score"].value
        is_supported = g["fact.season_support"].value
        root_count = g["fact.root_count"].value

        adjusted = score
        if school == "徐乐吾":
            if root_count >= 2:
                adjusted += 0.5
            if root_count == 0 and not is_supported:
                adjusted -= 0.5
            is_strong = adjusted >= 2.8
        elif school == "梁湘润":
            pattern_god = g["fact.pattern_god_raw"].value
            if pattern_god in ("比肩", "劫财") and not is_supported:
                adjusted -= 1.0
            is_strong = adjusted >= 2.5
        elif school == "袁树珊":
            c = self._chart
            assert c is not None
            if c.ten_god_count("食神") + c.ten_god_count("伤官") > 0 and not is_supported:
                adjusted += 0.5
            is_strong = adjusted >= 3.0
        elif school == "韦千里":
            is_strong = score >= 3.0
        else:
            is_strong = adjusted >= 2.8

        self._add(f"fact.{school}.body_strong", "身旺", FactType.ENUM,
                  "身旺" if is_strong else "身弱",
                  source=FactSource.DERIVED, confidence=0.75,
                  deps=("fact.strength_score", "fact.season_support", "fact.root_count"),
                  school=school,
                  explanation=f"{school}: raw={score}, adj={adjusted}")

    def _derive_climate(self, c: BaziChart) -> None:
        month = c.month_branch
        day = c.day_stem
        winter = {"亥", "子", "丑"}
        summer = {"巳", "午", "未"}

        if month in winter and day not in ("丙", "丁"):
            self._add("fact.needs_climate", "需调候", FactType.BOOLEAN, True,
                      source=FactSource.DERIVED, confidence=0.70,
                      deps=("fact.month_branch", "fact.day_stem"),
                      explanation=f"{day}{month}月: 冬寒需丙火暖局")
            self._add("fact.needs_bing_fire", "需丙火", FactType.BOOLEAN, True,
                      source=FactSource.DERIVED, confidence=0.70,
                      deps=("fact.needs_climate",))
        elif month in summer and day not in ("壬", "癸"):
            self._add("fact.needs_climate", "需调候", FactType.BOOLEAN, True,
                      source=FactSource.DERIVED, confidence=0.70,
                      deps=("fact.month_branch", "fact.day_stem"),
                      explanation=f"{day}{month}月: 夏燥需癸水润局")
            self._add("fact.needs_gui_water", "需癸水", FactType.BOOLEAN, True,
                      source=FactSource.DERIVED, confidence=0.70,
                      deps=("fact.needs_climate",))
        else:
            self._add("fact.needs_climate", "需调候", FactType.BOOLEAN, False,
                      source=FactSource.DERIVED, confidence=0.60,
                      deps=("fact.month_branch", "fact.day_stem"))

    def _derive_composite_facts(self) -> None:
        g = self._graph
        assert g is not None
        qi_sha = g["fact.七杀"].value
        zheng_yin = g["fact.正印"].value
        pian_yin = g["fact.偏印"].value
        shi_shen = g["fact.食神"].value
        shang_guan = g["fact.伤官数"].value
        zheng_guan = g["fact.正官"].value
        has_yin = zheng_yin + pian_yin >= 1
        has_sha = qi_sha >= 1

        self._add("fact.sha_yin_xiang_sheng_possible", "杀印相生可能", FactType.BOOLEAN,
                  has_sha and has_yin, confidence=0.75,
                  source=FactSource.DERIVED, deps=("fact.七杀", "fact.正印", "fact.偏印"))
        self._add("fact.shi_shen_zhi_sha_possible", "食神制杀可能", FactType.BOOLEAN,
                  has_sha and shi_shen >= 1, confidence=0.65,
                  source=FactSource.DERIVED, deps=("fact.七杀", "fact.食神"))

        body_strong = g.get("fact.body_strong")
        body_weak = g.get("fact.body_weak")
        bs = body_strong.value if body_strong else False
        bw = body_weak.value if body_weak else False

        bi_jie_deps = tuple(d for d in ["fact.body_strong"] if d in g)
        self._add("fact.bi_jie_duo_cai_tendency", "比劫夺财倾向", FactType.BOOLEAN,
                  bs and (g["fact.比肩"].value + g["fact.劫财"].value) >= 3,
                  confidence=0.75, source=FactSource.DERIVED,
                  deps=bi_jie_deps if bi_jie_deps else ("fact.strength_score",))

        if bw:
            self._add("fact.shen_ruo_sha_wang", "身弱杀旺", FactType.BOOLEAN,
                      qi_sha + zheng_guan >= 2, confidence=0.85,
                      source=FactSource.DERIVED, deps=("fact.body_weak",))
            cai = g["fact.财星"].value
            self._add("fact.cai_duo_shen_ruo", "财多身弱", FactType.BOOLEAN,
                      cai >= 1, confidence=0.70,
                      source=FactSource.DERIVED, deps=("fact.body_weak",))

        if shang_guan >= 1 and zheng_guan >= 1:
            self._add("fact.shang_guan_jian_guan", "伤官见官", FactType.BOOLEAN, True,
                      confidence=0.80, source=FactSource.DERIVED,
                      deps=("fact.伤官数", "fact.正官"))

    def _derive_pattern_facts(self, c: BaziChart) -> None:
        g = self._graph
        assert g is not None
        pattern_god = g["fact.pattern_god_raw"].value
        is_imbalanced = g["fact.element_imbalance"].value
        body_weak = g.get("fact.body_weak")
        bw = body_weak.value if body_weak else False

        if is_imbalanced and bw:
            self._add("fact.cong_ge_possible", "从格可能", FactType.BOOLEAN, True,
                      confidence=0.50, source=FactSource.DERIVED,
                      deps=("fact.element_imbalance", "fact.body_weak"))
            guan_sha = g["fact.官杀"].value
            cai = g["fact.财星"].value
            bi_jie = g["fact.比劫"].value
            yin = g["fact.印星"].value
            if guan_sha >= 4 and bi_jie < 2 and yin < 1:
                self._add("fact.cong_sha_ge", "从杀格", FactType.BOOLEAN, True,
                          confidence=0.70, source=FactSource.DERIVED,
                          deps=("fact.cong_ge_possible",))
            if cai >= 4 and bi_jie < 2 and yin < 1:
                self._add("fact.cong_cai_ge", "从财格", FactType.BOOLEAN, True,
                          confidence=0.65, source=FactSource.DERIVED,
                          deps=("fact.cong_ge_possible",))

        pattern_map = {
            "正官": "正官格", "七杀": "七杀格", "正财": "正财格", "偏财": "偏财格",
            "正印": "正印格", "偏印": "偏印格", "食神": "食神格", "伤官": "伤官格",
            "比肩": "建禄格", "劫财": "阳刃格",
        }
        pattern_type = pattern_map.get(pattern_god, f"{pattern_god}格")
        self._add("fact.pattern_type", "格局类型", FactType.ENUM, pattern_type,
                  confidence=0.75, source=FactSource.DERIVED,
                  deps=("fact.pattern_god_raw",))

    def _derive_school_pattern(self, school: str) -> None:
        g = self._graph
        assert g is not None
        pattern_type = g["fact.pattern_type"].value
        needs_climate = g["fact.needs_climate"].value
        explanation = f"{school}: pattern={pattern_type}, climate={needs_climate}"
        self._add(f"fact.{school}.pattern_assessment", "格局评估", FactType.ENUM,
                  pattern_type, confidence=0.70, source=FactSource.DERIVED,
                  deps=("fact.pattern_type", "fact.pattern_god_raw"),
                  school=school, explanation=explanation)

    # ═══════════════════════════════════════════════════════════
    # Stage 4: Meta Fact Compilation
    # ═══════════════════════════════════════════════════════════

    def _stage4_compile_meta(self) -> None:
        g = self._graph
        assert g is not None
        needs_climate = g["fact.needs_climate"].value
        if needs_climate:
            self._add("fact.meta.climate_overrides_pattern", "调候优先于格局",
                      FactType.BOOLEAN, True, confidence=0.90,
                      source=FactSource.META, deps=("fact.needs_climate",))

        # School agreement
        school_results: dict[str, str] = {}
        for school in self._schools_enabled:
            fid = f"fact.{school}.body_strong"
            if fid in g:
                school_results[school] = g[fid].value

        if school_results:
            values = list(school_results.values())
            total = len(values)
            agreement_count = values.count(values[0]) if values else 0

            if agreement_count == total:
                agreement, conf = "四家一致", 0.90
            elif agreement_count >= 3:
                agreement, conf = "三家一致", 0.70
            elif agreement_count >= 2:
                agreement, conf = "两两分歧", 0.40
            else:
                agreement, conf = "无共识", 0.20

            self._add("fact.meta.school_agreement", "学派共识度", FactType.ENUM,
                      agreement, confidence=conf, source=FactSource.META,
                      deps=tuple(f"fact.{s}.body_strong" for s in school_results))

            strong_votes = sum(1 for v in values if v == "身旺")
            consensus = "身旺" if strong_votes > total / 2 else "身弱"
            self._add("fact.meta.consensus_body", "共识身旺", FactType.ENUM,
                      consensus, confidence=conf, source=FactSource.META,
                      deps=("fact.meta.school_agreement",))

        # Sha-yin priority meta
        sha_yin_fact = g.get("fact.sha_yin_xiang_sheng_possible")
        shi_zhi_fact = g.get("fact.shi_shen_zhi_sha_possible")
        if sha_yin_fact and shi_zhi_fact and sha_yin_fact.value and shi_zhi_fact.value:
            self._add("fact.meta.sha_yin_priority", "杀印优先于食制",
                      FactType.BOOLEAN, True, confidence=0.65,
                      source=FactSource.META,
                      deps=("fact.sha_yin_xiang_sheng_possible",
                            "fact.shi_shen_zhi_sha_possible"))

    # ── Strength scoring ────────────────────────────────────

    @staticmethod
    def _compute_strength(c: BaziChart) -> tuple[float, list[str]]:
        score = 0.0
        evidence: list[str] = []
        if c.is_order_supporting():
            score += 2.0
            evidence.append(f"日主{c.day_stem}得月令{c.month_branch}之气 (+2.0)")
        root_count = c.count_roots_for(c.day_stem)
        score += root_count * 1.5
        if root_count > 0:
            evidence.append(f"通根{root_count}处 (+{root_count * 1.5})")
        day_elem = STEM_ELEMENT.get(c.day_stem, "")
        ally_count = sum(
            1 for p in c.all_pillars
            if p.stem != c.day_stem and STEM_ELEMENT.get(p.stem) == day_elem
        )
        score += ally_count * 1.0
        if ally_count > 0:
            evidence.append(f"天干同五行{ally_count}个 (+{ally_count})")
        evidence.append(f"总分={score}")
        return score, evidence
