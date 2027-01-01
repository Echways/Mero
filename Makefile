MANAGE := uv run --locked python src/manage.py
DEV := LOCAL_UID=$(shell id -u) LOCAL_GID=$(shell id -g) docker compose --project-directory . -p mero-dev -f deploy/compose.yml
PROD := docker compose --project-directory . -p mero-prod -f deploy/compose.prod.yml

.PHONY: help install install-dev makemigrations migrate run test lint format check clean
.PHONY: docker-up docker-down docker-build docker-logs docker-makemigrations docker-migrate docker-shell
.PHONY: docker-prod-up docker-prod-down docker-reset

help:
	@echo "Targets:"
	@echo "  install           Install runtime deps"
	@echo "  install-dev       Install dev deps"
	@echo "  makemigrations    Create migrations"
	@echo "  migrate           Apply migrations"
	@echo "  run               Run dev server"
	@echo "  test              Run tests"
	@echo "  lint              Run ruff"
	@echo "  typecheck         Run mypy"
	@echo "  format            Run black"
	@echo "  check             Run lint, type checks and tests"
	@echo "  docker-up         Start docker compose"
	@echo "  docker-down       Stop docker compose"
	@echo "  docker-makemigrations  Create migrations inside web container"
	@echo "  docker-migrate    Apply migrations inside web container"
	@echo "  docker-prod-up    Start production compose"
	@echo "  docker-prod-down  Stop production compose"
	@echo "  docker-reset      Reset dev compose volumes"

install:
	uv sync --locked --no-dev

install-dev:
	uv sync --locked

makemigrations:
	$(MANAGE) makemigrations

migrate:
	$(MANAGE) migrate

run:
	$(MANAGE) runserver 127.0.0.1:8000

test:
	uv run --locked pytest

lint:
	uv run --locked ruff check .

format:
	uv run --locked black .

.PHONY: typecheck
typecheck:
	PYTHONPATH=src:tests DJANGO_SETTINGS_MODULE=test_settings uv run --locked mypy src

check: lint typecheck test

clean:
	find src tests -name "__pycache__" -type d -prune -exec rm -rf {} +

# Docker helpers

docker-up:
	$(DEV) up --build

docker-down:
	$(DEV) down

docker-build:
	$(DEV) build

docker-logs:
	$(DEV) logs -f

docker-makemigrations:
	$(DEV) run --rm web python manage.py makemigrations

docker-migrate:
	$(DEV) run --rm web python manage.py migrate

docker-shell:
	$(DEV) exec web sh

docker-prod-up:
	$(PROD) up --build

docker-prod-down:
	$(PROD) down

docker-reset:
	@test "$(CONFIRM)" = "reset" || (echo "Requires CONFIRM=reset" && exit 1)
	$(DEV) down -v
