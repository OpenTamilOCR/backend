# Contributing to TamilOCR Backend

## Development Setup

```bash
git clone https://github.com/opentamilocr/tamilocr-backend
cd tamilocr-backend
cp .env.example .env
make dev-install
pre-commit install
```

## Code Quality

Before committing, run all quality checks:

```bash
make lint-all   # ruff format, ruff check, mypy
make test       # pytest with coverage
```

All quality checks must pass for CI to succeed:

- **ruff format** — code formatting
- **ruff check** — linting (E, F, W, I, N, UP, B, SIM, ARG, PTH)
- **mypy --strict** — type checking
- **pytest --cov --cov-fail-under=75** — tests with coverage gate

## CI/CD Pipeline

Push/PR to `main` triggers:

1. **lint** — formatting, linting, type checking
2. **test** — tests across Python 3.12/3.13/3.14 with PostgreSQL + Redis
3. **docker** — Docker build validation, compose check, push on main
4. **security** — dependency audit (pip-audit), container scan (Trivy), CodeQL, secret detection

## Release Process

1. Update `VERSION` and `version` in `pyproject.toml`
2. Commit: `chore: bump version to X.Y.Z`
3. Tag: `git tag vX.Y.Z && git push --tags`
4. CI builds Docker images and creates a GitHub Release

## Pre-commit Hooks

The repo uses pre-commit for:

- ruff lint + format
- mypy type checking
- Trailing whitespace / EOF fixes
- YAML validation
- Large file detection
- Merge conflict detection
- Private key detection
- uv.lock consistency

Install: `pre-commit install`
