from __future__ import annotations

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from tamilocr_backend.config import Settings
from tamilocr_backend.infrastructure.database.session import engines
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)


def _instrument_fastapi(app: FastAPI) -> None:
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app)
        logger.debug('FastAPI instrumented for OpenTelemetry')
    except ImportError:
        logger.warning('opentelemetry-instrumentation-fastapi not installed')


def _instrument_redis() -> None:
    try:
        from opentelemetry.instrumentation.redis import RedisInstrumentor

        RedisInstrumentor().instrument()
        logger.debug('Redis instrumented for OpenTelemetry')
    except ImportError:
        logger.warning('opentelemetry-instrumentation-redis not installed')


def _instrument_sqlalchemy() -> None:
    try:
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

        db_engine = engines.get('default')
        if db_engine is not None:
            SQLAlchemyInstrumentor().instrument(engine=db_engine)
            logger.debug('SQLAlchemy instrumented for OpenTelemetry')
    except ImportError:
        logger.warning('opentelemetry-instrumentation-sqlalchemy not installed')


def _instrument_celery() -> None:
    try:
        from opentelemetry.instrumentation.celery import CeleryInstrumentor

        CeleryInstrumentor().instrument()
        logger.debug('Celery instrumented for OpenTelemetry')
    except ImportError:
        logger.warning('opentelemetry-instrumentation-celery not installed')


def setup_opentelemetry(app: FastAPI, settings: Settings) -> None:
    if not settings.otel_enabled:
        logger.info('OpenTelemetry is disabled')
        return

    resource = Resource.create(
        {
            'service.name': settings.otel_service_name,
            'service.version': settings.app_version,
            'deployment.environment': settings.environment.value,
        }
    )

    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
    processor = BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)

    _instrument_fastapi(app)
    _instrument_redis()
    _instrument_sqlalchemy()
    _instrument_celery()

    logger.info(
        'OpenTelemetry initialized',
        service_name=settings.otel_service_name,
        endpoint=settings.otel_exporter_otlp_endpoint,
    )


def get_tracer(name: str | None = None) -> trace.Tracer:
    return trace.get_tracer(name or __name__)
