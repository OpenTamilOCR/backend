# Architecture

## Layer Diagram

```
┌──────────────────────────────────────────┐
│              API (FastAPI)                │
│  Routes · Middleware · Error Handlers     │
│  Validation · Rate Limiting · Auth        │
├──────────────────────────────────────────┤
│           Application (Services)          │
│  Auth · User · OCR · Dataset · Model      │
│  Benchmark · Job                          │
├──────────────────────────────────────────┤
│              Domain (Entities)            │
│  User · Job · Dataset · Model             │
│  Benchmark · Value Objects · Metrics      │
├──────────────────────────────────────────┤
│          Infrastructure (Adapters)        │
│  SQLAlchemy · Redis · Celery · Storage    │
│  Repositories · Logging · OpenTelemetry   │
└──────────────────────────────────────────┘
```

Dependencies point **inward**: API depends on Application, which depends on Domain, which depends on nothing. Infrastructure implements interfaces defined by Domain/Application.

## Key Decisions

| Decision | Rationale |
|---|---|
| **FastAPI** | Async-first, automatic OpenAPI, Pydantic validation |
| **SQLAlchemy 2.0 async** | Native async PostgreSQL with connection pooling |
| **Celery** | Mature task queue for background OCR/benchmark processing |
| **Structlog** | Structured JSON logging for production observability |
| **Clean Architecture** | Testability, swap infrastructure without changing business logic |
| **In-memory SQLite for tests** | Full isolation per test, no external DB needed |

## Request Flow

```
HTTP Request → Middleware Stack → Router → Dependency Injection → Service → Repository → DB
                                      ↕
                                Celery Worker (async tasks)
```

## Testing Strategy

- **Unit tests**: Services, repositories, entities (mocked DB)
- **API tests**: Full HTTP stack with SQLite in-memory
- **Worker tests**: Mocked DB session for Celery tasks
