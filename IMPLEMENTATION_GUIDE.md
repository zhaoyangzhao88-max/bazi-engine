# 八字命理推理引擎 (bazi-engine) — 完整实施计划与代码生成指南

> **版本**: 1.0.0  
> **日期**: 2026-05-29  
> **目标读者**: 其他 LLM 或开发者，根据本文档复现完整代码库或提出改进建议

---

## 目录

1. [项目概述](#1-项目概述)
2. [系统架构](#2-系统架构)
3. [核心常量与数据结构](#3-核心常量与数据结构)
4. [四柱计算器 (pillar_calculator)](#4-四柱计算器-pillar_calculator)
5. [节气计算模块 (jieqi)](#5-节气计算模块-jieqi)
6. [命盘解析器 (parser)](#6-命盘解析器-parser)
7. [事实系统 (facts)](#7-事实系统-facts)
8. [四家学派系统 (schools)](#8-四家学派系统-schools)
9. [时间推演系统 (temporal)](#9-时间推演系统-temporal)
10. [推理引擎 (engine)](#10-推理引擎-engine)
11. [治理系统 (governance)](#11-治理系统-governance)
12. [API服务](#12-api服务)
13. [前端 (frontend)](#13-前端-frontend)
14. [测试策略](#14-测试策略)
15. [开发过程中的Bug与修复](#15-开发过程中的bug与修复)
16. [已知局限与改进建议](#16-已知局限与改进建议)
17. [依赖与环境](#17-依赖与环境)

---

## 1. 项目概述

### 1.1 项目目标

bazi-engine 是一个生产级八字命理推理引擎，具备以下核心能力：

- **四柱计算**: 根据阳历出生日期时间精确计算年柱、月柱、日柱、时柱
- **节气精算**: 使用 `lunarcalendar` 库计算精确到小时的节气时刻
- **四家投票共识**: 集成徐乐吾、梁湘润、袁树珊、韦千里四家学派，通过投票机制达成共识
- **时间推演**: 大运、流年、流月计算与时间线可视化
- **治理守护**: 幻觉检测、偏见检查、不确定性量化、认知边界守卫
- **SSE 流式推送**: 6步渐进式推理过程的实时流式输出

### 1.2 技术栈选择

| 层面 | 技术 | 版本要求 | 理由 |
|------|------|---------|------|
| 语言 | Python | >=3.11 | 类型标注、dataclass、match语法支持 |
| Web框架 | FastAPI | >=0.115.0 | 异步支持、SSE流式、自动OpenAPI文档 |
| 数据验证 | Pydantic | >=2.10.0 | 请求/响应模型验证 |
| 天文历法 | lunarcalendar | >=0.0.9 | 精确节气时刻计算 |
| 图算法 | networkx | >=3.4 | 事实DAG图构建 |
| HTTP客户端 | httpx | >=0.27.0 | LLM网关调用 |
| 规则存储 | PyYAML | >=6.0.0 | YAML规则文件解析 |
| 限流 | slowapi | >=0.1.9 | API速率限制 |
| 前端 | React 19 + TypeScript + Vite | - | 6步渐进式推理控制台 |

### 1.3 项目范围

**包含**:
- 完整四柱计算（含立春分界、节气定月）
- YAML规则DSL解析与编译
- 事实DAG图构建与派生
- 四家学派编译器框架
- 共识引擎投票机制
- 大运/流年/流月时间推演
- 治理系统（幻觉检测、偏见检查）
- FastAPI + SSE流式API
- 92个测试用例

**不包含 (v1.0)**:
- 紫微斗数完整实现（仅有框架占位）
- 真太阳时经度修正（使用标准北京时间）
- 多语言国际化

---

## 2. 系统架构

### 2.1 整体架构 — 数据流

```
用户输入 (阳历日期时间 + 性别)
    │
    ▼
┌─────────────────────────────────────────┐
│  PillarCalculator (四柱计算器)            │
│  ├── 年柱: 60甲子循环 + 立春分界         │
│  ├── 月柱: 五虎遁 + 节气定月             │
│  ├── 日柱: 基准日偏移                    │
│  └── 时柱: 五鼠遁                        │
└─────────────────┬───────────────────────┘
                  │ (year, month, day, hour 干支)
                  ▼
┌─────────────────────────────────────────┐
│  ChartParser (命盘解析器)                │
│  ├── 构建 BaziChart 对象                 │
│  ├── 计算五行统计                        │
│  ├── 计算十神                            │
│  └── 计算藏干                            │
└─────────────────┬───────────────────────┘
                  │ BaziChart
                  ▼
┌─────────────────────────────────────────┐
│  FactCompiler (事实编译器)               │
│  ├── Stage 1: 基础事实注入              │
│  ├── Stage 2: 十神/五行派生              │
│  ├── Stage 3: 生克关系链                │
│  └── Stage 4: 强弱/用神推断              │
└─────────────────┬───────────────────────┘
                  │ FactGraph (DAG)
                  ▼
┌─────────────────────────────────────────┐
│  RuleCompiler (规则编译器)               │
│  ├── DSL Parser: YAML → AST             │
│  └── 编译为 CompiledRule                │
└─────────────────┬───────────────────────┘
                  │ CompiledRule[]
                  ▼
┌─────────────────────────────────────────┐
│  InferenceRuntime (推理运行时)           │
│  ├── 状态机: IDLE→LOADED→...→OUTPUT     │
│  ├── EvalContext: 条件求值               │
│  └── ConflictResolver: 冲突消解          │
└─────────────────┬───────────────────────┘
                  │ RuleMatchResult[]
                  ▼
┌─────────────────────────────────────────┐
│  SchoolRuntime (四家学派运行时)          │
│  ├── Xu Leyu (徐乐吾: 格局+调候)        │
│  ├── Liang Xiangrun (梁湘润: 三轨+金不换)│
│  ├── Yuan Shushan (袁树珊: 命宫+小限)    │
│  └── Wei Qianli (韦千里: 八步法+转角论)  │
└─────────────────┬───────────────────────┘
                  │ SchoolVerdict[]
                  ▼
┌─────────────────────────────────────────┐
│  ConsensusEngine (共识引擎)              │
│  └── 投票法: 4家一致=高, 3家=中, 2家=低   │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  TemporalRuntime (时间推演)              │
│  ├── DaYun (大运: 顺逆排布)              │
│  ├── LiuNian (流年)                      │
│  ├── LiuYue (流月)                       │
│  └── DestinyTimeline (时间线)            │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  GovernanceEngine (治理引擎)             │
│  ├── 幻觉检测                            │
│  ├── 偏见检查                            │
│  ├── 不确定性量化                        │
│  └── 认知边界守卫                        │
└─────────────────┬───────────────────────┘
                  │
                  ▼
            BaziInferenceResponse → API 输出 / 前端渲染
```

### 2.2 模块划分与职责

| 模块 | 文件路径 | 职责 |
|------|---------|------|
| `calculator` | `src/bazi_engine/calculator/` | 四柱计算、节气精算 |
| `parser` | `src/bazi_engine/parser/` | 命盘解析、DSL规则解析 |
| `models` | `src/bazi_engine/models/` | 领域模型 (BaziChart, Rule, EvalResult) |
| `facts` | `src/bazi_engine/facts/` | 事实图DAG、四阶段编译 |
| `eval` | `src/bazi_engine/eval/` | AST求值、条件上下文 |
| `engine` | `src/bazi_engine/engine/` | 推理运行时状态机、冲突消解 |
| `schools` | `src/bazi_engine/schools/` | 四家学派编译器、共识引擎 |
| `temporal` | `src/bazi_engine/temporal/` | 大运/流年/流月、时间线 |
| `governance` | `src/bazi_engine/governance/` | 幻觉检测、偏见、不确定性 |
| `rules` | `src/bazi_engine/rules/` | YAML规则加载 |
| `llm` | `src/bazi_engine/llm/` | DeepSeek LLM网关 |
| `api` | `src/bazi_engine/api/` | FastAPI服务、SSE流式 |
| `constants` | `src/bazi_engine/constants.py` | 全局常量单源 |

### 2.3 目录结构 (完整文件树)

```
bazi-engine/
├── pyproject.toml                    # 项目配置、依赖、构建
├── Makefile                          # 常用命令快捷方式
├── README.md                         # 项目说明
├── Dockerfile.backend                # Docker后端镜像
├── docker-compose.yml                # Docker编排
├── IMPLEMENTATION_GUIDE.md           # 本文档
│
├── rules/                            # YAML规则文件
│   ├── base/                         # 基础规则
│   └── auto_extracted/               # 典籍自动提取规则
│
├── src/
│   └── bazi_engine/
│       ├── __init__.py               # 版本: 1.0.0
│       ├── constants.py              # 全局常量 (251行)
│       │
│       ├── calculator/               # 四柱计算
│       │   ├── __init__.py
│       │   ├── pillar_calculator.py  # 四柱计算器 (242行)
│       │   └── jieqi.py              # 节气精算 (151行)
│       │
│       ├── parser/                   # 解析器
│       │   ├── __init__.py
│       │   ├── chart_parser.py       # 命盘解析
│       │   └── dsl_parser.py         # DSL规则解析 + ConditionParser
│       │
│       ├── models/                   # 领域模型
│       │   ├── __init__.py
│       │   ├── chart.py              # BaziChart
│       │   ├── rule.py               # Rule, CompiledRule, RuleResult
│       │   ├── eval_result.py        # EvalResult
│       │   └── fact.py               # Fact
│       │
│       ├── facts/                    # 事实系统
│       │   ├── __init__.py
│       │   ├── fact_graph.py         # FactGraph DAG
│       │   ├── fact_compiler.py      # FactCompiler 四阶段管线
│       │   └── fact_tables.py        # 查表数据
│       │
│       ├── eval/                     # 求值引擎
│       │   ├── __init__.py
│       │   ├── ast_nodes.py          # AST节点定义
│       │   └── context.py            # EvalContext
│       │
│       ├── engine/                   # 推理引擎
│       │   ├── __init__.py
│       │   ├── runtime.py            # InferenceRuntime 状态机
│       │   └── conflict_resolver.py  # ConflictResolver
│       │
│       ├── schools/                  # 四家学派
│       │   ├── __init__.py
│       │   ├── base.py               # SchoolCompiler 基类
│       │   ├── config.py             # 学派配置
│       │   ├── result.py             # SchoolVerdict
│       │   ├── runtime.py            # SchoolRuntime
│       │   ├── consensus.py          # ConsensusEngine
│       │   └── compilers/
│       │       ├── __init__.py
│       │       ├── xu_leyu.py        # 徐乐吾编译器
│       │       ├── liang.py          # 梁湘润编译器
│       │       ├── yuan.py           # 袁树珊编译器
│       │       └── wei.py            # 韦千里编译器
│       │
│       ├── temporal/                 # 时间推演
│       │   ├── __init__.py
│       │   ├── dayun.py              # 大运方向 (顺逆)
│       │   ├── annual.py             # 流年/流月
│       │   ├── start_age.py          # 起运年龄
│       │   ├── state.py              # DaYunPillar, LiuNianPillar
│       │   ├── overlay.py            # TemporalOverlayEngine
│       │   ├── runtime.py            # TemporalRuntime
│       │   ├── timeline.py           # DestinyTimeline
│       │   └── jieqi.py              # 节气 (委托calculator.jieqi)
│       │
│       ├── governance/               # 治理系统
│       │   ├── __init__.py
│       │   ├── engine.py             # GovernanceEngine
│       │   ├── hallucination.py      # 幻觉检测
│       │   ├── bias.py               # 偏见检查
│       │   ├── uncertainty.py        # 不确定性
│       │   ├── boundary.py           # 认知边界
│       │   ├── reinforcement.py      # 强化学习接口
│       │   └── models.py             # 治理数据模型
│       │
│       ├── rules/                    # 规则管理
│       │   ├── __init__.py
│       │   └── loader.py             # YAML规则加载
│       │
│       ├── llm/                      # LLM网关
│       │   ├── __init__.py
│       │   └── deepseek.py           # DeepSeek共情流
│       │
│       └── api/                      # API服务
│           ├── __init__.py
│           ├── app.py                # FastAPI应用入口
│           ├── middleware.py         # CORS、限流等中间件
│           ├── models.py             # Pydantic响应模型
│           └── routes/
│               ├── __init__.py
│               ├── health.py         # GET /api/health
│               ├── inference.py      # POST /api/inference + SSE
│               └── llm.py            # POST /api/llm/analyze
│
├── tests/
│   ├── conftest.py                   # pytest fixtures
│   ├── unit/                         # 单元测试 (13个文件)
│   │   ├── test_pillar_calculator.py # 13个测试 (含golden cases)
│   │   ├── test_chart.py
│   │   ├── test_chart_parser.py
│   │   ├── test_conflict_resolver.py
│   │   ├── test_consensus.py
│   │   ├── test_dsl_parser.py
│   │   ├── test_eval_context.py
│   │   ├── test_fact_compiler.py
│   │   ├── test_fact_graph.py
│   │   ├── test_governance.py
│   │   ├── test_runtime.py
│   │   ├── test_schools.py
│   │   └── test_temporal.py
│   ├── integration/                  # 集成测试
│   │   ├── test_api.py
│   │   └── test_inference_pipeline.py
│   └── golden/                       # 黄金测试数据
│
└── frontend/                         # React前端
    ├── package.json
    ├── vite.config.ts                # 代理 → localhost:8002
    ├── tsconfig.app.json
    └── src/
        ├── main.tsx
        ├── App.tsx
        └── pages/
            └── InferenceDashboard.tsx # 6步渐进式控制台
```

---

## 3. 核心常量与数据结构

文件: `src/bazi_engine/constants.py` (251行)

### 3.1 天干地支常量

```python
# 10天干 — 标准顺序
TIANGAN = "甲乙丙丁戊己庚辛壬癸"
# 索引: 甲=0, 乙=1, 丙=2, 丁=3, 戊=4, 己=5, 庚=6, 辛=7, 壬=8, 癸=9

# 12地支 — 标准顺序
DIZHI = "子丑寅卯辰巳午未申酉戌亥"
# 索引: 子=0, 丑=1, 寅=2, 卯=3, 辰=4, 巳=5, 午=6, 未=7, 申=8, 酉=9, 戌=10, 亥=11

# 60甲子 = 天干(10) × 地支(12) 的最小公倍数循环
# 甲子(0) → 乙丑(1) → 丙寅(2) → ... → 癸亥(59) → 甲子(0)
```

### 3.2 五行映射

```python
# 五行 — 相生顺序
WUXING = "木火土金水"

# 天干 → 五行 (每两个天干共享一个五行)
STEM_ELEMENT: dict[str, str] = {
    "甲": "木", "乙": "木",   # 甲乙属木
    "丙": "火", "丁": "火",   # 丙丁属火
    "戊": "土", "己": "土",   # 戊己属土
    "庚": "金", "辛": "金",   # 庚辛属金
    "壬": "水", "癸": "水",   # 壬癸属水
}

# 地支 → 五行
BRANCH_ELEMENT: dict[str, str] = {
    "寅": "木", "卯": "木",                   # 寅卯属木
    "巳": "火", "午": "火",                   # 巳午属火
    "辰": "土", "未": "土", "戌": "土", "丑": "土",  # 辰未戌丑属土
    "申": "金", "酉": "金",                   # 申酉属金
    "亥": "水", "子": "水",                   # 亥子属水
}
```

### 3.3 阴阳属性

```python
# 天干 → 阴阳 (奇数位=阳, 偶数位=阴)
STEM_YIN_YANG: dict[str, str] = {
    "甲": "阳", "乙": "阴", "丙": "阳", "丁": "阴",
    "戊": "阳", "己": "阴", "庚": "阳", "辛": "阴",
    "壬": "阳", "癸": "阴",
}

YANG_STEMS = frozenset("甲丙戊庚壬")  # 阳干
YIN_STEMS  = frozenset("乙丁己辛癸")  # 阴干

# 地支 → 阴阳
BRANCH_YIN_YANG: dict[str, str] = {
    "子": "阳", "丑": "阴", "寅": "阳", "卯": "阴",
    "辰": "阳", "巳": "阴", "午": "阳", "未": "阴",
    "申": "阳", "酉": "阴", "戌": "阳", "亥": "阴",
}
```

### 3.4 地支藏干

```python
# 每个地支内藏有天干 (本气/中气/余气)
HIDDEN_STEMS: dict[str, list[tuple[str, str]]] = {
    "子": [("癸", "本气")],
    "丑": [("己", "本气"), ("癸", "中气"), ("辛", "余气")],
    "寅": [("甲", "本气"), ("丙", "中气"), ("戊", "余气")],
    "卯": [("乙", "本气")],
    "辰": [("戊", "本气"), ("乙", "中气"), ("癸", "余气")],
    "巳": [("丙", "本气"), ("庚", "中气"), ("戊", "余气")],
    "午": [("丁", "本气"), ("己", "中气")],
    "未": [("己", "本气"), ("丁", "中气"), ("乙", "余气")],
    "申": [("庚", "本气"), ("壬", "中气"), ("戊", "余气")],
    "酉": [("辛", "本气")],
    "戌": [("戊", "本气"), ("辛", "中气"), ("丁", "余气")],
    "亥": [("壬", "本气"), ("甲", "中气")],
}
```

### 3.5 五行生克

```python
# 相生循环: key 生 value
WUXING_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}

# 相克循环: key 克 value
WUXING_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
```

### 3.6 地支六冲

```python
BRANCH_CHONG = {
    "子": "午", "丑": "未", "寅": "申", "卯": "酉",
    "辰": "戌", "巳": "亥", "午": "子", "未": "丑",
    "申": "寅", "酉": "卯", "戌": "辰", "亥": "巳",
}
```

### 3.7 十神

```python
SHI_SHEN_NAMES = [
    "比肩", "劫财",   # 同类: 与日主同五行
    "食神", "伤官",   # 我生: 日主所生
    "正财", "偏财",   # 我克: 日主所克
    "正官", "七杀",   # 克我: 克日主
    "正印", "偏印",   # 生我: 生日主
]

# 十神分组 (用于规则条件匹配)
SHI_SHEN_COMPOSITE = {
    "官杀": ["正官", "七杀"],
    "比劫": ["比肩", "劫财"],
    "印星": ["正印", "偏印"],
    "食伤": ["食神", "伤官"],
    "财星": ["正财", "偏财"],
}
```

### 3.8 学派常量

```python
ALL_SCHOOLS = ["徐乐吾", "梁湘润", "袁树珊", "韦千里"]

# 书籍 → 学派映射
BOOK_SCHOOL_MAP = {
    "徐乐吾": "徐乐吾", "梁湘润": "梁湘润",
    "袁树珊": "袁树珊", "韦千里": "韦千里",
    "千里命稿": "韦千里", "滴天髓阐微": "任铁樵",
    "子平真诠评注": "徐乐吾", "穷通宝鉴评注": "徐乐吾",
    "三命通会": "万民英", "渊海子平": "徐升",
    # ... (更多映射)
}
```

---

## 4. 四柱计算器 (pillar_calculator)

文件: `src/bazi_engine/calculator/pillar_calculator.py` (242行)

### 4.1 核心数据结构

```python
from dataclasses import dataclass

@dataclass
class PillarResult:
    """单柱计算结果"""
    gan: str              # 天干 (如 "甲")
    zhi: str              # 地支 (如 "子")
    wuxing: tuple[str, str]  # (天干五行, 地支五行)

@dataclass
class ComputedPillars:
    """四柱计算结果"""
    year: PillarResult
    month: PillarResult
    day: PillarResult
    hour: PillarResult
```

### 4.2 年柱算法

**基准**: 1984年 = 甲子年 (天干甲=0, 地支子=0)

```python
def _year_ganzhi(year: int) -> tuple[str, str]:
    """年柱计算 — 60甲子循环"""
    offset = (year - 1984) % 60
    return TIANGAN[offset % 10], DIZHI[offset % 12]
```

**示例**:
- 1971年: offset = (1971-1984) % 60 = (-13) % 60 = 47
  - 天干: 47 % 10 = 7 → 辛
  - 地支: 47 % 12 = 11 → 亥
  - 结果: **辛亥** ✓

**关键**: 年柱的实际使用年份可能不等于公历年份，因为八字以**立春**为年界（见 4.2a）。

#### 4.2a 立春年界处理

立春约在公历2月3-5日。出生日在立春之前者，年柱使用上一年的干支。

```python
# 在 PillarCalculator.compute() 中:
branch_idx, effective_year = determine_month_branch(solar, solar.year)
# effective_year 可能 = solar.year - 1 (若出生日在立春之前)
year_gan, year_zhi = _year_ganzhi(effective_year)
```

**示例**: 1993年1月15日 → 在1993年立春(~2月4日)之前 → effective_year = 1992 → 壬申年

### 4.3 月柱算法

月柱计算包含两个子问题: **月支** (由节气决定) 和 **月干** (由五虎遁公式计算)。

#### 4.3a 月支 — 节气定月

月支不由公历月份决定，而由**节 (Jie)** 的精确时刻决定。12个节对应12个月的开始:

| 节 | API ID | 约公历日期 | 月支 | 地支索引 |
|----|--------|-----------|------|---------|
| 立春 | 0 | 2月3-5日 | 寅 | 2 |
| 惊蛰 | 2 | 3月5-6日 | 卯 | 3 |
| 清明 | 4 | 4月4-5日 | 辰 | 4 |
| 立夏 | 6 | 5月5-6日 | 巳 | 5 |
| 芒种 | 8 | 6月5-6日 | 午 | 6 |
| 小暑 | 10 | 7月6-7日 | 未 | 7 |
| 立秋 | 12 | 8月7-8日 | 申 | 8 |
| 白露 | 14 | 9月7-8日 | 酉 | 9 |
| 寒露 | 16 | 10月7-8日 | 戌 | 10 |
| 立冬 | 18 | 11月7-8日 | 亥 | 11 |
| 大雪 | 20 | 12月6-7日 | 子 | 0 |
| 小寒 | 22 | 次年1月5-6日 | 丑 | 1 |

月支由 `determine_month_branch()` 函数计算 (详见第5章)。

#### 4.3b 月干 — 五虎遁年上起月法

**公式**:
```
月干索引 = (五虎遁偏移 + 月距寅月数) % 10
```

**五虎遁偏移表** (`_YEAR_GAN_MONTH_OFFSET`):

| 年干 | 偏移值 | 口诀 | 寅月天干 |
|------|-------|------|---------|
| 甲/己 | 2 | 甲己之年丙作首 | 丙(=2) |
| 乙/庚 | 4 | 乙庚之岁戊为头 | 戊(=4) |
| 丙/辛 | 6 | 丙辛之岁寻庚上 | 庚(=6) |
| 丁/壬 | 8 | 丁壬壬寅顺水流 | 壬(=8) |
| 戊/癸 | 0 | 戊癸之年甲好求 | 甲(=0) |

**月距寅月数**: `(月支索引 - 2) % 12`

| 月支 | 索引 | 距寅月 |
|------|------|-------|
| 寅 | 2 | 0 |
| 卯 | 3 | 1 |
| 辰 | 4 | 2 |
| 巳 | 5 | 3 |
| 午 | 6 | 4 |
| 未 | 7 | 5 |
| 申 | 8 | 6 |
| 酉 | 9 | 7 |
| 戌 | 10 | 8 |
| 亥 | 11 | 9 |
| 子 | 0 | 10 |
| 丑 | 1 | 11 |

**关键**: 丑月的月距寅月数 = (1-2) % 12 = 11 (Python 模运算结果非负)，**不是 -1**。这是开发中遇到的一个重要Bug（详见第15章）。

**完整实现**:
```python
def _month_ganzhi(solar_dt, year_gan):
    from bazi_engine.calculator.jieqi import determine_month_branch

    branch_idx, effective_year = determine_month_branch(solar_dt, solar_dt.year)
    eff_year_gan, eff_year_zhi = _year_ganzhi(effective_year)

    gan_offset = _YEAR_GAN_MONTH_OFFSET.get(eff_year_gan, 0)
    month_offset_from_yin = (branch_idx - 2) % 12
    gan_idx = (gan_offset + month_offset_from_yin) % 10

    return TIANGAN[gan_idx], DIZHI[branch_idx], effective_year, eff_year_gan, eff_year_zhi
```

**示例**: 1971年3月8日
- 年干: 辛 (索引7)
- 节气: 惊蛰(~3月6日)后、清明(~4月5日)前 → 卯月 (索引3)
- 五虎遁偏移: 丙/辛→6
- 月距寅月: (3-2) % 12 = 1
- 月干: (6+1) % 10 = 7 → 辛
- 结果: **辛卯** ✓

### 4.4 日柱算法

**基准**: 1900年1月1日 ≈ 甲戌日 (天干甲=0, 地支戌=10)

```python
def _day_ganzhi(solar_date: datetime) -> tuple[str, str]:
    base = datetime(1900, 1, 1)
    delta = (solar_date - base).days
    gan_idx = (0 + delta) % 10      # 甲=0 起
    zhi_idx = (10 + delta) % 12     # 戌=10 起
    return TIANGAN[gan_idx], DIZHI[zhi_idx]
```

**示例**: 1971年3月8日
- delta = (1971-03-08 - 1900-01-01).days = 26000 (约)
- 天干: (0 + 26000) % 10 → 对应壬
- 地支: (10 + 26000) % 12 → 对应辰
- 结果: **壬辰** ✓

### 4.5 时柱算法

#### 4.5a 时辰映射

```python
_HOUR_TO_BRANCH = [
    ((23, 1), "子"),   # 23:00-01:00 → 子时
    ((1, 3), "丑"),    # 01:00-03:00 → 丑时
    ((3, 5), "寅"),    # 03:00-05:00 → 寅时
    ((5, 7), "卯"),    # 05:00-07:00 → 卯时
    ((7, 9), "辰"),    # 07:00-09:00 → 辰时
    ((9, 11), "巳"),   # 09:00-11:00 → 巳时
    ((11, 13), "午"),  # 11:00-13:00 → 午时
    ((13, 15), "未"),  # 13:00-15:00 → 未时
    ((15, 17), "申"),  # 15:00-17:00 → 申时
    ((17, 19), "酉"),  # 17:00-19:00 → 酉时
    ((19, 21), "戌"),  # 19:00-21:00 → 戌时
    ((21, 23), "亥"),  # 21:00-23:00 → 亥时
]
```

#### 4.5b 时干 — 五鼠遁日上起时法

**公式**:
```
时干索引 = (五鼠遁偏移 + 时辰地支索引) % 10
```

**五鼠遁偏移表** (`_DAY_GAN_HOUR_OFFSET`):

| 日干 | 偏移值 | 口诀 | 子时天干 |
|------|-------|------|---------|
| 甲/己 | 0 | 甲己还加甲 | 甲(=0) |
| 乙/庚 | 2 | 乙庚丙作初 | 丙(=2) |
| 丙/辛 | 4 | 丙辛从戊起 | 戊(=4) |
| 丁/壬 | 6 | 丁壬庚子居 | 庚(=6) |
| 戊/癸 | 8 | 戊癸何方发, 壬子是真途 | 壬(=8) |

```python
def _hour_ganzhi(day_gan: str, hour: int) -> tuple[str, str]:
    hour_zhi = "子"  # default for 23:00-01:00
    for (start, end), zhi in _HOUR_TO_BRANCH:
        if start <= hour < end:
            hour_zhi = zhi
            break

    gan_offset = _DAY_GAN_HOUR_OFFSET.get(day_gan, 0)
    zhi_offset = DIZHI.index(hour_zhi)
    gan_idx = (gan_offset + zhi_offset) % 10
    return TIANGAN[gan_idx], hour_zhi
```

**示例**: 日干=壬, 17:15 (酉时)
- 五鼠遁偏移: 丁/壬→6
- 酉=地支索引9
- 时干: (6+9) % 10 = 5 → 己
- 结果: **己酉** ✓

### 4.6 主入口

```python
class PillarCalculator:
    @staticmethod
    def compute(birth_date: str, birth_time: str) -> ComputedPillars:
        solar = datetime.strptime(f"{birth_date} {birth_time}", "%Y-%m-%d %H:%M")
        hour_int = solar.hour

        # 月柱使用节气定月 (同时确定 effective_year)
        month_gan, month_zhi, eff_year, eff_year_gan, eff_year_zhi = (
            _month_ganzhi(solar, "")
        )
        year_gan, year_zhi = eff_year_gan, eff_year_zhi  # 立春分界
        day_gan, day_zhi = _day_ganzhi(solar)
        hour_gan, hour_zhi = _hour_ganzhi(day_gan, hour_int)

        return ComputedPillars(year=..., month=..., day=..., hour=...)
```

---

## 5. 节气计算模块 (jieqi)

### 5.1 calculator/jieqi.py — 精确节气时刻

文件: `src/bazi_engine/calculator/jieqi.py` (151行)

使用 `lunarcalendar.solarterm.specified_solar_term(year, id)` 获取精确节气时刻。

#### 5.1a API ID 映射

```python
# lunarcalendar API: specified_solar_term(year, id)
# id=0..23 对应24节气, 偶数ID为"节", 奇数ID为"气"
# 我们只需要12个"节"

_JIE_INFO: dict[int, tuple[str, int]] = {
    0:  ("立春", 2),   # 寅月起始
    2:  ("惊蛰", 3),   # 卯月起始
    4:  ("清明", 4),   # 辰月起始
    6:  ("立夏", 5),   # 巳月起始
    8:  ("芒种", 6),   # 午月起始
    10: ("小暑", 7),   # 未月起始
    12: ("立秋", 8),   # 申月起始
    14: ("白露", 9),   # 酉月起始
    16: ("寒露", 10),  # 戌月起始
    18: ("立冬", 11),  # 亥月起始
    20: ("大雪", 0),   # 子月起始
    22: ("小寒", 1),   # 丑月起始
}
```

#### 5.1b UTC → 北京时间

```python
_BEIJING_TZ = timezone(timedelta(hours=8))

@lru_cache(maxsize=256)
def _get_jie_utc(year: int, jie_id: int) -> datetime:
    """缓存单个节气的UTC时刻"""
    return specified_solar_term(year, jie_id)

def _to_beijing(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_BEIJING_TZ)
```

#### 5.1c determine_month_branch 算法

```python
def determine_month_branch(birth_datetime, year) -> tuple[int, int]:
    """
    返回: (月支索引, 实际年份)

    算法:
    1. 获取 (year-1) 的大雪、小寒
    2. 获取 year 的全部12节
    3. 获取 year 的小寒 (实际在 year+1 的1月)
    4. 按时间排序
    5. 从后向前找到第一个 <= birth_datetime 的节
    6. 若 birth < 立春, effective_year = year - 1
    """
```

**详细步骤**:

```python
def determine_month_branch(birth_datetime: datetime, year: int) -> tuple[int, int]:
    # 1. 确保北京时间
    if birth_datetime.tzinfo is None:
        birth_dt = birth_datetime.replace(tzinfo=_BEIJING_TZ)
    else:
        birth_dt = birth_datetime.astimezone(_BEIJING_TZ)

    # 2. 构建完整的节气边界列表
    jie_list = []

    # 前一年的 大雪(ID=20→子月) 和 小寒(ID=22→丑月, 在year年1月)
    for jie_id in (20, 22):
        _, branch_idx = _JIE_INFO[jie_id]
        utc_dt = _get_jie_utc(year - 1, jie_id)
        jie_list.append((_to_beijing(utc_dt), branch_idx))

    # 当年的12个节
    for jie_id in range(0, 24, 2):
        _, branch_idx = _JIE_INFO[jie_id]
        utc_dt = _get_jie_utc(year, jie_id)
        jie_list.append((_to_beijing(utc_dt), branch_idx))

    # 当年的小寒 (实际在year+1年1月, 用于12月底出生)
    utc_dt = _get_jie_utc(year, 22)
    jie_list.append((_to_beijing(utc_dt), _JIE_INFO[22][1]))

    # 3. 排序
    jie_list.sort()

    # 4. 获取立春时刻 (年界判定)
    lichun_dt = _to_beijing(_get_jie_utc(year, 0))

    # 5. 从后向前找第一个 <= birth_dt 的节
    effective_branch = 0
    for i in range(len(jie_list) - 1, -1, -1):
        jie_dt, branch_idx = jie_list[i]
        if birth_dt >= jie_dt:
            effective_branch = branch_idx
            break

    # 6. 年界判定
    effective_year = year
    if birth_dt < lichun_dt:
        effective_year = year - 1

    return effective_branch, effective_year
```

### 5.2 temporal/jieqi.py — 委托实现

文件: `src/bazi_engine/temporal/jieqi.py`

```python
def get_nearest_jieqi(birth_datetime: datetime) -> datetime:
    """返回出生时刻之前最近的节气时刻 (用于起运年龄计算)"""
    from bazi_engine.calculator.jieqi import get_jie_dates

    # 确保北京时间
    if birth_datetime.tzinfo is None:
        birth_dt = birth_datetime.replace(tzinfo=_BEIJING_TZ)
    else:
        birth_dt = birth_datetime.astimezone(_BEIJING_TZ)

    # 收集 (year-1) 和 year 的所有节
    all_jie = []
    for y in (birth_dt.year - 1, birth_dt.year):
        for jie_dt, _name, _branch in get_jie_dates(y):
            all_jie.append(jie_dt)
    all_jie.sort()

    # 从后向前找 <= birth_dt 的节
    for jie_dt in reversed(all_jie):
        if birth_dt >= jie_dt:
            return jie_dt.replace(tzinfo=None)

    return all_jie[0].replace(tzinfo=None)
```

---

## 6. 命盘解析器 (parser)

### 6.1 ChartParser — 命盘数据解析

文件: `src/bazi_engine/parser/chart_parser.py`

将四柱干支字符串解析为 `BaziChart` 对象:

```python
class ChartParser:
    @staticmethod
    def parse(year: str, month: str, day: str, hour: str, gender: str) -> BaziChart:
        """
        参数:
            year: 年柱, 如 "辛亥"
            month: 月柱, 如 "辛卯"
            day: 日柱, 如 "壬辰"
            hour: 时柱, 如 "己酉"
            gender: "男" 或 "女"

        返回:
            BaziChart 对象, 包含:
            - day_stem: 日主天干
            - month_branch: 月令地支
            - five_elements: 五行统计
            - ten_gods: 十神映射
            - hidden_stems: 藏干
        """
```

### 6.2 DSLParser — YAML规则解析

文件: `src/bazi_engine/parser/dsl_parser.py`

将YAML规则文件解析为 `CompiledRule` 对象。包含 `ConditionParser` 处理各种条件类型:

**条件类型**:
- `pillar`: 四柱干支匹配
- `ten_shen`: 十神条件 `{name: "七杀", count: {gte: 1}}`
- `derived_fact`: 派生事实 `{name: "身旺", expected: true}`
- `element_count`: 五行计数
- `rule_fired`: 规则触发 `{rule_id: "..."}`
- `wuxing_relation`: 五行关系

**重要**: 条件中的 `ten_shen`, `derived_fact`, `rule_fired` 的值是嵌套dict, ConditionParser 需要从中提取 `name` 或 `rule_id` 字符串。

---

## 7. 事实系统 (facts)

### 7.1 FactGraph — 事实DAG图

文件: `src/bazi_engine/facts/fact_graph.py`

使用 `networkx.DiGraph` 构建事实的有向无环图:

```python
class FactGraph:
    def __init__(self):
        self._graph = nx.DiGraph()
        self._facts: dict[str, Any] = {}

    def set_fact(self, name: str, value: Any, evidence: list[str] = []):
        """设置事实节点"""

    def get_fact_value(self, name: str) -> Any:
        """获取事实值 (便捷方法)"""
        return self._facts.get(name)

    def derive(self, name: str, value: Any, parents: list[str]):
        """派生事实, 建立依赖边"""
```

### 7.2 FactCompiler — 四阶段编译管线

文件: `src/bazi_engine/facts/fact_compiler.py`

```python
class FactCompiler:
    def compile(self, chart: BaziChart) -> FactGraph:
        """四阶段事实编译"""
        graph = FactGraph()

        # Stage 1: 基础事实注入
        # - 日主天干, 月令地支, 四柱干支
        self._stage1_base_facts(chart, graph)

        # Stage 2: 十神/五行派生
        # - 从干支派生十神, 五行统计
        self._stage2_ten_gods(chart, graph)

        # Stage 3: 生克关系链
        # - 五行相生相克关系
        self._stage3_relations(chart, graph)

        # Stage 4: 强弱/用神推断
        # - 身旺/身弱判断, 用神推荐
        self._stage4_strength(chart, graph)

        return graph
```

---

## 8. 四家学派系统 (schools)

### 8.1 学派编译器

| 文件 | 学派 | 核心方法 |
|------|------|---------|
| `compilers/xu_leyu.py` | 徐乐吾 | 格局分析 + 调候用神 |
| `compilers/liang.py` | 梁湘润 | 三轨分析 + 金不换 |
| `compilers/yuan.py` | 袁树珊 | 命宫 + 小限 + 十六字法 |
| `compilers/wei.py` | 韦千里 | 八步法 + 转角论 |

所有编译器继承自 `SchoolCompiler` 基类 (`schools/base.py`):

```python
class SchoolCompiler(ABC):
    @abstractmethod
    def compile(self, chart: BaziChart, facts: FactGraph) -> list[SchoolVerdict]:
        """分析命盘, 返回学派结论列表"""
```

### 8.2 共识引擎

文件: `src/bazi_engine/schools/consensus.py`

```python
class ConsensusEngine:
    def vote(self, verdicts: dict[str, list[SchoolVerdict]]) -> list[ConsensusAspect]:
        """
        投票法共识:
        - 4家一致 → 置信度=高
        - 3家一致 → 置信度=中 (记少数派警告)
        - 2:2分歧 → 置信度=低 (等事实验证)
        """
```

### 8.3 学派运行时

文件: `src/bazi_engine/schools/runtime.py`

```python
class SchoolRuntime:
    def run_all(self, chart: BaziChart, facts: FactGraph) -> dict[str, list[SchoolVerdict]]:
        """并行运行四家学派编译器"""
```

---

## 9. 时间推演系统 (temporal)

### 9.1 大运方向 (dayun.py)

文件: `src/bazi_engine/temporal/dayun.py`

```python
class FlowDirection(Enum):
    FORWARD = "forward"    # 顺行
    BACKWARD = "backward"  # 逆行

def resolve_direction(gender: str, year_stem: str) -> FlowDirection:
    """
    阳年男 or 阴年女 → FORWARD (顺行)
    阴年男 or 阳年女 → BACKWARD (逆行)
    """
    is_yang = year_stem in YANG_STEMS
    is_male = gender == "male"
    if (is_yang and is_male) or (not is_yang and not is_male):
        return FlowDirection.FORWARD
    return FlowDirection.BACKWARD
```

### 9.2 起运年龄 (start_age.py)

文件: `src/bazi_engine/temporal/start_age.py`

**规则**: 3天 = 1年 (传统近似法)

```python
def calculate_start_age(birth_datetime, nearest_jieqi_datetime) -> int:
    """
    起运年龄 = 出生到最近节气的天数 / 3 (四舍五入)
    结果限制在 [1, 12] 范围内
    """
    delta = abs((nearest_jieqi_datetime - birth_datetime).days)
    age = round(delta / 3)
    return max(1, min(12, age))
```

### 9.3 大运排布

大运从月柱开始，顺行则月柱+1,+2,...，逆行则月柱-1,-2,...

每步大运10年。干支按60甲子循环排列。

```python
# 示例: 月柱=辛卯, 顺行
# 第1步大运: 壬辰 (辛卯+1)
# 第2步大运: 癸巳 (辛卯+2)
# 第3步大运: 甲午 (辛卯+3)
# ...
```

### 9.4 流年/流月

```python
class AnnualFlowGenerator:
    def generate(self, start_year: int, end_year: int) -> list[AnnualFlow]:
        """生成流年序列 (每年一个干支)"""

class AnnualFlow:
    year: int
    stem: str
    branch: str
    ten_god: str  # 流年天干对日主的十神
```

### 9.5 时间线

```python
class DestinyTimeline:
    @staticmethod
    def compute(chart, overlay, start_age) -> DestinyTimeline:
        """
        计算人生阶段时间线:
        - phases: 人生阶段列表 (名称, 年龄范围, 解释)
        - da_yun_sequence: 大运序列
        - key_transition_years: 关键转折年份
        """
```

---

## 10. 推理引擎 (engine)

### 10.1 InferenceRuntime 状态机

文件: `src/bazi_engine/engine/runtime.py`

```python
class InferenceState(Enum):
    IDLE = auto()         # 初始状态
    LOADED = auto()       # 规则已加载
    DERIVED = auto()      # 事实已派生
    MATCHED = auto()      # 规则已匹配
    RESOLVED = auto()     # 冲突已消解
    SYNTHESIZED = auto()  # 结果已综合
    ERROR = auto()        # 错误状态

class InferenceRuntime:
    def load_rules(self, rules: list[dict]):
        """加载YAML规则 → 编译为 CompiledRule"""

    def run(self, chart: BaziChart) -> InferenceResult:
        """
        状态机驱动推理:
        IDLE → load_rules → LOADED
        LOADED → FactCompiler.compile → DERIVED
        DERIVED → EvalContext.evaluate → MATCHED
        MATCHED → ConflictResolver.resolve → RESOLVED
        RESOLVED → synthesize → SYNTHESIZED
        """

    def run_multi_school(self, chart: BaziChart):
        """运行四家学派分析"""
```

### 10.2 冲突消解

文件: `src/bazi_engine/engine/conflict_resolver.py`

```python
class ConflictResolver:
    def resolve(self, matches: list[RuleMatchResult]) -> list[RuleMatchResult]:
        """
        冲突消解策略:
        1. 按 layer (层) 排序
        2. 同层按 priority (优先级) 排序
        3. 按 confidence (置信度) 排序
        4. blocking 规则优先
        """
```

---

## 11. 治理系统 (governance)

### 11.1 治理引擎

文件: `src/bazi_engine/governance/engine.py`

```python
class GovernanceEngine:
    def evaluate_governance(self, consensus_result, narrative_output="") -> GovernanceReport:
        """
        治理评估:
        1. 幻觉检测: 检查推理结论是否有充分证据
        2. 偏见检查: 检查是否存在学派偏见
        3. 不确定性量化: 综合置信度评估
        4. 认知边界: 标记超出系统能力的判断

        返回:
        - overall_governance_score: 0.0-1.0
        - governance_band: A/B/C/D
        - risks: 风险项列表
        - recommended_confidence_modifier: 置信度修正因子
        """
```

### 11.2 子模块

| 文件 | 职责 |
|------|------|
| `hallucination.py` | 幻觉检测 — 无证据支撑的结论标记 |
| `bias.py` | 偏见检查 — 学派偏见、文化偏见 |
| `uncertainty.py` | 不确定性量化 — 概率性表述 |
| `boundary.py` | 认知边界 — 生死/疾病等超出能力范围 |
| `reinforcement.py` | 强化学习接口 — 用户反馈收集 |

---

## 12. API服务

### 12.1 FastAPI应用

文件: `src/bazi_engine/api/app.py`

```python
app = FastAPI(
    title="BaZi Engine API",
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# 路由:
# GET  /api/health               — 健康检查
# POST /api/inference            — 同步推理
# GET  /api/inference/stream     — SSE 6步流式推送
# POST /api/llm/analyze          — DeepSeek共情叙事
# GET  /api/llm/analyze/stream   — DeepSeek流式叙事
```

### 12.2 请求格式

```json
{
    "name": "张三",
    "gender": "male",
    "birth_year": 1971,
    "birth_month": 3,
    "birth_day": 8,
    "birth_hour": 17,
    "birth_minute": 15,
    "birthPlace": "北京"
}
```

### 12.3 SSE 流式推送

6步渐进式推理的SSE事件格式:

```
data: {"step": 1, "status": "running", "label": "天文真太阳时定位纠偏"}
data: {"step": 1, "status": "done", "label": "天文真太阳时定位纠偏", "pillars": {...}}
data: {"step": 2, "status": "running", "label": "学术分界参数调和"}
data: {"step": 2, "status": "done", "label": "学术分界参数调和", "day_stem": "壬", ...}
data: {"step": 3, "status": "running", "label": "八字格局共振排盘"}
data: {"step": 3, "status": "done", "label": "八字格局共振排盘", "schools_map": {...}}
data: {"step": 4, "status": "running", "label": "紫微斗数十二宫垣叠盘"}
data: {"step": 4, "status": "done", "label": "紫微斗数十二宫垣叠盘"}
data: {"step": 5, "status": "running", "label": "能量曲线平滑构建"}
data: {"step": 5, "status": "done", "label": "能量曲线平滑构建", "timeline": {...}}
data: {"step": 6, "status": "running", "label": "报告生成与治理核查"}
data: {"step": 6, "status": "done", "label": "报告生成与治理核查", "governance_score": 0.85}
data: {"step": 0, "status": "complete"}
```

### 12.4 推理路由实现要点

```python
@router.post("/inference", response_model=BaziInferenceResponse)
async def inference(request: Request) -> BaziInferenceResponse:
    """使用 Request 对象获取 body (非 dict 参数)"""
    body = await request.json()
    return _run_full_inference(body)
```

**注意**: 不能使用 `async def inference(body: dict)` — FastAPI 的 dict body 解析在某些版本下有兼容性问题。使用 `Request` 对象 + `await request.json()` 更可靠。

---

## 13. 前端 (frontend)

### 13.1 技术栈

- React 19 + TypeScript + Vite
- Tailwind CSS v4
- ReactFlow (DAG可视化)
- html2canvas + jsPDF (PDF导出)

### 13.2 组件树

```
App.tsx
├── IntakeForm              → 生辰输入表单
└── InferenceDashboard      → 6步推理控制台
    ├── TimelineVisualizer      → 能量曲线 + 大运/流年时间线
    ├── CounselorNarrativePanel → 咨询师叙事
    ├── DagVisualizer           → 事实DAG推理图
    ├── ControversyPanel        → 四家学派争议记录
    ├── ConclusionsPanel        → 推理结论汇总
    ├── DeepSeekReportPanel     → DeepSeek共情流报告
    └── ProgressTracker         → 6步进度指示器
```

### 13.3 Vite代理配置

```typescript
// vite.config.ts
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8002',  // 后端端口
        changeOrigin: true,
      },
    },
  },
})
```

---

## 14. 测试策略

### 14.1 测试结构

```
tests/
├── conftest.py                    # 共享 fixtures
├── unit/                          # 13个单元测试文件
│   ├── test_pillar_calculator.py  # 13个测试 (含5个golden + 3个立春)
│   ├── test_chart.py              # BaziChart 模型测试
│   ├── test_chart_parser.py       # 命盘解析测试
│   ├── test_conflict_resolver.py  # 冲突消解测试
│   ├── test_consensus.py          # 共识引擎测试
│   ├── test_dsl_parser.py         # DSL解析测试
│   ├── test_eval_context.py       # 求值上下文测试
│   ├── test_fact_compiler.py      # 事实编译测试
│   ├── test_fact_graph.py         # 事实图测试
│   ├── test_governance.py         # 治理系统测试
│   ├── test_runtime.py            # 推理运行时测试
│   ├── test_schools.py            # 学派系统测试
│   └── test_temporal.py           # 时间推演测试
├── integration/                   # 集成测试
│   ├── test_api.py                # API端点测试
│   └── test_inference_pipeline.py # 端到端推理测试
└── golden/                        # 黄金测试数据
```

### 14.2 测试命令

```bash
# 全部测试 (92个)
PYTHONPATH=src python -m pytest tests/ -v

# 按子系统
PYTHONPATH=src python -m pytest tests/unit/ -v
PYTHONPATH=src python -m pytest tests/integration/ -v

# 单文件
PYTHONPATH=src python -m pytest tests/unit/test_pillar_calculator.py -v

# 带覆盖率
PYTHONPATH=src python -m pytest tests/ --cov=bazi_engine -v
```

### 14.3 Golden Test Cases

| 出生日期时间 | 年柱 | 月柱 | 日柱 | 时柱 | 说明 |
|-------------|------|------|------|------|------|
| 1971-03-08 17:15 | 辛亥 | 辛卯 | 壬辰 | 己酉 | 用户验证 |
| 1993-05-15 10:00 | 癸酉 | 丁巳 | 丙申 | 癸巳 | 立夏后芒种前 |
| 1993-06-04 12:00 | 癸酉 | 丁巳 | 丙辰 | 甲午 | 立夏后芒种前 |
| 1990-05-15 10:30 | 庚午 | 辛巳 | 庚辰 | 辛巳 | 经典案例 |
| 2024-01-20 12:00 | 癸卯 | 乙丑 | 癸未 | 戊午 | 立春前,丑月 |
| 1993-02-02 12:00 | 壬申 | 癸丑 | 甲寅 | 庚午 | 立春前→上年 |
| 1993-01-15 12:00 | 壬申 | 癸丑 | 丙申 | 甲午 | 立春前→上年 |

---

## 15. 开发过程中的Bug与修复

### Bug 1: 五虎遁偏移值全部错误

**问题**: `_YEAR_GAN_MONTH_OFFSET` 的值全部多了1:

```python
# 错误值:
_YEAR_GAN_MONTH_OFFSET = {
    "甲": 3, "己": 3,   # 应为 2
    "乙": 5, "庚": 5,   # 应为 4
    "丙": 7, "辛": 7,   # 应为 6
    "丁": 9, "壬": 9,   # 应为 8
    "戊": 1, "癸": 1,   # 应为 0
}
```

**原因**: 偏移值代表**寅月的天干索引**, 口诀中:
- 甲己之年**丙**作首 → 丙在天干中的索引=2 (不是3)
- 乙庚之岁**戊**为头 → 戊=4 (不是5)
- 丙辛之岁寻**庚**上 → 庚=6 (不是7)

**修复**: 全部减1:

```python
_YEAR_GAN_MONTH_OFFSET = {
    "甲": 2, "己": 2,   # 丙=2
    "乙": 4, "庚": 4,   # 戊=4
    "丙": 6, "辛": 6,   # 庚=6
    "丁": 8, "壬": 8,   # 壬=8
    "戊": 0, "癸": 0,   # 甲=0
}
```

### Bug 2: 月支使用公历月份

**问题**: 原始代码 `zhi_idx = (solar_month + 1) % 12` 将公历月份直接映射到地支。

**后果**: 3月8日被算作辰月(4), 实际应为卯月(3), 因为惊蛰(3月6日)后才是卯月。

**修复**: 使用 `determine_month_branch()` 基于精确节气时刻确定月支。

### Bug 3: 年柱忽略立春分界

**问题**: `_year_ganzhi(solar.year)` 始终使用公历年份。

**后果**: 1993年1月15日出生被算作癸酉年, 实际应为壬申年 (1993年立春约在2月4日)。

**修复**: `determine_month_branch()` 返回 `effective_year`, 立春前使用 `year - 1`。

### Bug 4: 丑月天干特殊case错误

**问题**: 开发过程中错误地添加了丑月特殊处理:

```python
# 错误代码:
if branch_idx == 1:  # 丑月
    gan_idx = (gan_offset - 1) % 10
else:
    month_offset_from_yin = branch_idx - 2
    gan_idx = (gan_offset + month_offset_from_yin) % 10
```

**原因**: 误认为 `(1 - 2) % 12` 会得到 -1 (某些语言的行为), 但在 Python 中 `(-1) % 12 = 11`, 所以统一模运算对丑月也正确。

**验证**:
- 壬申年(offset=8) 丑月(branch=1): `(8 + (1-2)%12) % 10 = (8+11) % 10 = 19 % 10 = 9` → 癸丑 ✓
- 癸卯年(offset=0) 丑月(branch=1): `(0 + 11) % 10 = 1` → 乙丑 ✓

**修复**: 移除特殊case, 使用统一公式:
```python
month_offset_from_yin = (branch_idx - 2) % 12
gan_idx = (gan_offset + month_offset_from_yin) % 10
```

### Bug 5: DSL解析器 dict 处理

**问题**: YAML 规则中的 `ten_shen`, `derived_fact`, `rule_fired` 条件是嵌套dict:
```yaml
ten_shen: {name: "七杀", count: {gte: 1}}
```

但 `ConditionParser` 直接将整个dict作为字符串参数传递, 导致 `unhashable type: 'dict'` 错误。

**修复**: 在 `ConditionParser` 中提取嵌套字段:
```python
# ten_shen: 从 {name: "七杀", count: {...}} 提取 name
if isinstance(value, dict):
    symbol_name = value.get("name", str(value))
```

### Bug 6: FastAPI body 解析

**问题**: `async def inference(body: dict)` 在某些情况下无法正确解析 JSON body, 返回 400 错误。

**修复**: 使用 `Request` 对象:
```python
async def inference(request: Request) -> BaziInferenceResponse:
    body = await request.json()
```

### Bug 7: FactGraph 缺失方法

**问题**: 推理路由中调用 `fact_graph.get_fact_value("身旺")` 但 `FactGraph` 没有此方法。

**修复**: 添加便捷方法:
```python
def get_fact_value(self, name: str) -> Any:
    return self._facts.get(name)
```

### Bug 8: temporal/jieqi.py 桩实现

**问题**: `get_nearest_jieqi()` 返回 `birth_datetime + timedelta(days=21)`, 这是一个占位实现, 导致起运年龄计算不准。

**修复**: 委托给 `calculator.jieqi.get_jie_dates()` 获取真实节气数据。

---

## 16. 已知局限与改进建议

### 16.1 当前已知问题

| 问题 | 影响 | 优先级 |
|------|------|--------|
| 真太阳时未修正 | 出生地与标准时区偏差未校正 | 中 |
| 紫微斗数为占位 | 第4步无实际计算 | 低 |
| 起运年龄用默认值5 | SSE流中 start_age=5 为硬编码 | 中 |
| 日柱基准精度 | 1900-01-01=甲戌需验证更多边界case | 低 |
| 空亡计算缺失 | 未实现六甲空亡 | 中 |

### 16.2 推荐改进方向

1. **真太阳时修正**: 根据出生地经度修正时间 (每度≈4分钟)
2. **紫微斗数实现**: 安星法 + 十二宫 + 四化飞星
3. **大运起运精确化**: 将 `start_age=5` 替换为 `calculate_start_age()` 的实际计算
4. **更多Golden测试**: 添加更多边界case (节气当日、子时跨日)
5. **规则引擎增强**: 支持规则权重、动态置信度调整

### 16.3 扩展建议

- **数据库持久化**: 保存推理结果, 支持查询历史
- **多语言**: 英文/日文/韩文命理术语翻译
- **移动端**: React Native 或 Flutter 客户端
- **ML增强**: 用历史命例训练置信度校准模型

---

## 17. 依赖与环境

### 17.1 Python依赖

```toml
# pyproject.toml
[project]
name = "bazi-engine"
version = "1.0.0"
requires-python = ">=3.11"

dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.32.0",
    "pydantic>=2.10.0",
    "networkx>=3.4",
    "lunarcalendar>=0.0.9",
    "httpx>=0.27.0",
    "python-dotenv>=1.0.0",
    "pyyaml>=6.0.0",
    "slowapi>=0.1.9",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-cov>=6.0",
    "pytest-asyncio>=0.24.0",
    "ruff>=0.8.0",
    "mypy>=1.13",
]
```

### 17.2 环境配置

```bash
# 安装
pip install -e ".[dev]"

# 运行API
uvicorn bazi_engine.api.app:app --reload --port 8002

# 运行测试
PYTHONPATH=src python -m pytest tests/ -v

# 代码质量
ruff check src/ tests/
mypy src/
```

### 17.3 前端依赖

```json
{
  "dependencies": {
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "reactflow": "^11.x",
    "html2canvas": "^1.x",
    "jspdf": "^2.x",
    "zustand": "^4.x",
    "clsx": "^2.x",
    "tailwind-merge": "^2.x",
    "lucide-react": "^0.x"
  },
  "devDependencies": {
    "typescript": "^5.x",
    "vite": "^6.x",
    "tailwindcss": "^4.x",
    "@tailwindcss/vite": "^4.x",
    "vitest": "^3.x"
  }
}
```

---

## 附录A: 验证案例详解

### A.1 用户验证案例: 1971-03-08 17:15

**步骤分解**:

1. **年柱**: 1971年, offset=(1971-1984)%60=47, 天干=47%10=7→辛, 地支=47%12=11→亥 → **辛亥**
2. **节气判定**: 惊蛰1971年3月6日13:34(北京时间) < 出生3月8日17:15 < 清明4月5日 → **卯月**(索引3)
3. **月干**: 辛年→偏移6, 月距寅=(3-2)%12=1, 月干=(6+1)%10=7→辛 → **辛卯**
4. **日柱**: delta=(1971-03-08 - 1900-01-01).days, 天干→壬, 地支→辰 → **壬辰**
5. **时柱**: 日干=壬→偏移6, 17:15=酉时(索引9), 时干=(6+9)%10=5→己 → **己酉**

**最终**: 辛亥 辛卯 壬辰 己酉 ✓

### A.2 立春分界案例: 1993-01-15 12:00

1. 1993年立春≈2月4日, 出生1月15日在立春之前
2. effective_year = 1992 → 壬申年
3. 小寒1993年1月5日 < 出生1月15日 < 立春2月4日 → **丑月**(索引1)
4. 壬年→偏移8, 月距寅=(1-2)%12=11, 月干=(8+11)%10=9→癸 → **癸丑**

**最终**: 壬申 癸丑 丙申 甲午 ✓

---

## 附录B: 规则YAML格式

```yaml
# rules/base/example.yaml
- id: "example_rule_001"
  name: "示例规则"
  layer: 1
  priority: 5
  schools: ["徐乐吾"]
  tags: ["格局"]
  conditions:
    - type: pillar
      position: day
      gan: "甲"
    - type: ten_shen
      value:
        name: "七杀"
        count:
          gte: 1
  result:
    texts:
      - "日主甲木见七杀, 主性格刚毅果断"
    confidence: 0.8
```

---

*文档结束 — 总计覆盖 60 个源文件, 92 个测试用例, 7 个已知Bug修复记录。*
