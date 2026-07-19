# Changelog

All notable changes to TamilOCR Backend are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project scaffolding and architecture
- FastAPI application with clean architecture (API → Application → Domain → Infrastructure)
- User authentication system (JWT-based registration, login, refresh, logout)
- OCR processing pipeline with Tesseract integration
- Model management and versioning
- Dataset management with version tracking
- Benchmark runner for model evaluation
- Background job processing with Celery
- API key management for programmatic access
- Rate limiting (sliding window per-IP/user)
- Prometheus metrics endpoint
- OpenTelemetry tracing integration
- Structured logging with structlog
- Database migrations with Alembic
- Async SQLAlchemy with PostgreSQL
- Redis caching layer
- CORS configuration
- Security headers middleware
- Request ID middleware
- Payload size limiting
- Docker Compose for local development
- Multi-stage Docker build
- Comprehensive test suite with pytest
- GitHub Actions CI pipeline

[Unreleased]: https://github.com/opentamilocr/tamilocr-backend
