.PHONY: setup format lint types scan test check

setup:
	uv sync --locked

format:
	uv run --locked ruff check --fix .
	uv run --locked ruff format .

lint:
	uv run --locked ruff check .
	uv run --locked ruff format --check .

types:
	uv run --locked pyrefly check

scan:
	SKYLOS_NO_TELEMETRY=1 uv run --locked --with skylos==5.12.0 skylos . -a --gate --no-upload --no-clipboard --format concise

test:
	uv run --locked pytest -q

check: lint types scan test
