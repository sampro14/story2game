.DEFAULT_GOAL := help
.PHONY: help install lint format typecheck test test-py test-js cov check demo example fixtures demo-site serve docker-build docker-up docker-demo clean

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install: ## Install deps (incl. dev) and git hooks
	uv sync --all-extras
	uv run pre-commit install

lint: ## Ruff lint + format check
	uv run ruff check src tests scripts
	uv run ruff format --check src tests scripts

format: ## Auto-format and fix lint
	uv run ruff format src tests scripts
	uv run ruff check --fix src tests scripts

typecheck: ## mypy (strict)
	uv run mypy

test-py: ## Python tests
	uv run pytest

test-js: ## Runtime parity tests (node --test)
	npm test

test: test-py test-js ## All tests

cov: ## Tests with coverage report
	uv run pytest --cov --cov-report=term-missing

check: lint typecheck test ## Everything CI runs

demo: ## Offline build of the example (replay provider, no API key)
	uv run story2game build examples/pay-by-friday/scripts -c config/offline.yaml --out data --approve

example: ## Regenerate the example's manifest, report and placeholder assets
	uv run story2game build examples/pay-by-friday/scripts -c config/offline.yaml --out data --build-id example --export dist/example
	cp dist/example/manifest.json dist/example/report.json examples/pay-by-friday/
	rm -rf examples/pay-by-friday/assets && cp -R dist/example/assets examples/pay-by-friday/assets

fixtures: ## Regenerate replay fixtures and golden routes from the example game
	uv run python scripts/make_fixtures.py
	uv run python scripts/gen_golden_routes.py

demo-site: ## Build the static GitHub Pages demo and serve it on :8080
	python3 scripts/build_demo.py _site
	python3 -m http.server 8080 -d _site

serve: ## Run API + runtime with live reload (offline config)
	uv run story2game serve -c config/offline.yaml --reload

docker-build: ## Build the production image
	docker build -t story2game:latest .

docker-up: ## Run with docker compose (needs ANTHROPIC_API_KEY)
	docker compose up --build

docker-demo: ## Run with docker compose, offline replay provider
	S2G_CONFIG=config/offline.yaml docker compose up --build

clean: ## Remove local build outputs and caches
	rm -rf data dist .cache .pytest_cache .mypy_cache .ruff_cache .coverage
