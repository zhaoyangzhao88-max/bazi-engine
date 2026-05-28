# BaZi Engine

A production-grade BaZi (八字) inference engine with four-school voting consensus, temporal analysis, and governance guards.

## Features

- **Four-School Voting System**: 徐乐吾 / 梁湘润 / 袁树珊 / 韦千里 ensemble inference
- **Fact Graph DAG**: Dependency-tracked fact derivation with cycle detection
- **874 YAML Rules**: Hand-written + auto-extracted from 11 classical texts
- **Temporal Engine**: 大运 / 流年 / 叠盘 analysis
- **Governance Engine**: Hallucination detection, bias guards, uncertainty quantification
- **SSE Streaming API**: Progressive 6-step inference visualization
- **React 19 Frontend**: Interactive dashboard with DAG visualization

## Quick Start

### Backend

```bash
# Install
pip install -e ".[dev]"

# Run API server
uvicorn bazi_engine.api.app:app --reload --port 8000

# Run tests
pytest tests/ -v
```

### Frontend

```bash
cd frontend
npm install
npm run dev  # http://localhost:3000
```

### Docker

```bash
docker compose up -d
# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
# API Docs: http://localhost:8000/api/docs
```

## Architecture

```
ChartParser → FactCompiler (4 stages) → SchoolRuntime (4 schools)
    → ConsensusEngine → TemporalRuntime → GovernanceEngine → API
```

## Project Structure

```
src/bazi_engine/
    models/       Core data models (BaziChart, BaseFact, Rule, EvalResult)
    calculator/   Astronomical pillar computation (lunarcalendar)
    parser/       Chart parsing + YAML DSL compilation
    facts/        FactGraph DAG + 4-stage FactCompiler
    eval/         AST evaluation (EvalContext, evaluator)
    engine/       InferenceRuntime 7-state FSM + ConflictResolver
    schools/      Four school compilers + ConsensusEngine
    temporal/     大运/流年/叠盘 computation
    governance/   Bias/hallucination/uncertainty detection
    rules/        YAML rule loading
    llm/          DeepSeek integration (optional)
    api/          FastAPI unified API layer
```

## License

MIT
