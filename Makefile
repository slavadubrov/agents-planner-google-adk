.DEFAULT_GOAL := help
.PHONY: help setup run web format lint types scan test check

TASK ?= Plan agents that answer customer emails

help: ## List the targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-z0-9_-]+:.*## / {printf "  %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Install the locked packages
	uv sync --locked

run: ## Write a plan, for example make run TASK="Plan agents that ..." (paid: Gemini)
	uv run --locked adk run agents_planner "$(TASK)"

web: ## Open the agents in the browser, at http://127.0.0.1:8000 (paid: Gemini)
	uv run --locked adk web

format: ## Sort imports, apply safe fixes, format
	uv run --locked ruff check --fix .
	uv run --locked ruff format .

lint: ## Ruff
	uv run --locked ruff check .
	uv run --locked ruff format --check .

types: ## Pyrefly
	uv run --locked pyrefly check

scan: ## Skylos: secrets, security findings, vulnerable dependencies
	SKYLOS_NO_TELEMETRY=1 uv run --locked skylos . -a --gate --no-upload --no-clipboard --format concise

test: ## Run the planner against a local fake server, no key and no cost
	uv run --locked pytest -q

check: lint types scan test ## Everything above; run it before a commit
