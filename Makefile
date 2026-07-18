SHELL := /bin/bash
.ONESHELL:
.SHELLFLAGS := -eu -o pipefail -c

.PHONY: help install dev-install lint format typecheck test test-unit test-integration test-api clean build run dev docker-build docker-up docker-down migrate migration db-shell worker flower worker-dev

help:
	@echo "TamilOCR Backend - Development Makefile"
	@echo ""
	@echo "Setup:"
	@echo "  install          Install production dependencies"
	@echo "  dev-install      Install all dependencies (including dev)"
	@echo ""
	@echo "Quality:"
	@echo "  lint             Run ruff linter"
	@echo "  format           Run ruff formatter"
	@echo "  typecheck        Run mypy type checker"
	@echo "  lint-all         Run all linters"
	@echo ""
	@echo "Testing:"
	@echo "  test             Run all tests"
	@echo "  test-unit        Run unit tests only"
	@echo "  test-integration Run integration tests"
	@echo "  test-api         Run API tests"
	@echo "  test-cov         Run tests with coverage"
	@echo ""
	@echo "Database:"
	@echo "  migrate          Run pending migrations"
	@echo "  migration        Create a new migration"
	@echo "  db-shell         Open database shell"
	@echo ""
	@echo "Docker:"
	@echo "  docker-build     Build Docker image"
	@echo "  docker-up        Start all services"
	@echo "  docker-down      Stop all services"
	@echo ""
	@echo "Development:"
	@echo "  dev              Run development server with hot reload"
	@echo "  run              Run production server"
	@echo ""
	@echo "Workers:"
	@echo "  worker           Run Celery worker"
	@echo "  worker-dev       Run Celery worker with hot reload (watchfiles)"
	@echo "  flower           Run Celery Flower monitoring"

install:
	pip install -e .

dev-install:
	pip install -e ".[dev]"

lint:
	ruff check src/ tests/

format:
	ruff format src/ tests/

typecheck:
	mypy src/

lint-all: lint format typecheck

test:
	python -m pytest tests/ -v --tb=short

test-unit:
	python -m pytest tests/unit -v --tb=short

test-integration:
	python -m pytest tests/integration -v --tb=short

test-api:
	python -m pytest tests/api -v --tb=short

test-cov:
	python -m pytest tests/ -v --tb=short --cov=src/tamilocr_backend --cov-report=term --cov-report=html

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .coverage htmlcov/ .mypy_cache/ .ruff_cache/ dist/ build/

dev:
	uvicorn tamilocr_backend.main:create_app --reload --host 0.0.0.0 --port 8000 --factory

run:
	uvicorn tamilocr_backend.main:create_app --host 0.0.0.0 --port 8000 --factory

migrate:
	alembic upgrade head

migration:
	@read -p "Migration name: " name; alembic revision --autogenerate -m "$$name"

docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

worker:
	celery -A tamilocr_backend.workers.celery_app worker --loglevel=INFO --concurrency=2

worker-dev:
	watchfiles "celery -A tamilocr_backend.workers.celery_app worker --loglevel=INFO --concurrency=1" src/

flower:
	celery -A tamilocr_backend.workers.celery_app flower --port=5555 --loglevel=INFO

db-shell:
	docker compose exec db psql -U tamilocr -d tamilocr
