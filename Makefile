.PHONY: help install dev test lint format typecheck run docker-build docker-up clean

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Python Backend ──────────────────────────────────────────

install: ## Install production dependencies
	pip install -e .

dev: ## Install development dependencies
	pip install -e ".[dev]"

test: ## Run all tests with coverage
	pytest tests/ --cov=bazi_engine --cov-report=term-missing -v

test-unit: ## Run unit tests only
	pytest tests/unit/ -v

test-integration: ## Run integration tests only
	pytest tests/integration/ -v

lint: ## Run ruff linter
	ruff check src/ tests/

format: ## Auto-fix linting issues
	ruff check --fix src/ tests/
	ruff format src/ tests/

typecheck: ## Run mypy type checking
	mypy src/

run: ## Start the API server (dev mode)
	uvicorn bazi_engine.api.app:app --reload --port 8000

# ── Frontend ────────────────────────────────────────────────

frontend-install: ## Install frontend dependencies
	cd frontend && npm install

frontend-dev: ## Start frontend dev server
	cd frontend && npm run dev

frontend-build: ## Build frontend for production
	cd frontend && npm run build

frontend-test: ## Run frontend tests
	cd frontend && npm run test

# ── Docker ──────────────────────────────────────────────────

docker-build: ## Build Docker images
	docker compose build

docker-up: ## Start all services
	docker compose up -d

docker-down: ## Stop all services
	docker compose down

docker-logs: ## View service logs
	docker compose logs -f

# ── Maintenance ─────────────────────────────────────────────

clean: ## Remove build artifacts and caches
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	rm -rf dist/ build/ *.egg-info .coverage htmlcov/

count-rules: ## Count loaded YAML rules
	@find rules/ -name "*.yaml" -o -name "*.yml" | wc -l
