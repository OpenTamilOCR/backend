# Stage 1: Build wheels
FROM python:3.13-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /build

# Only copy dependency manifest for layer caching
COPY pyproject.toml .
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /wheels .

# Stage 2: Runtime
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore \
    DEBIAN_FRONTEND=noninteractive \
    TZ=UTC \
    PYTHONPATH=/app/src

# Install runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    tesseract-ocr \
    tesseract-ocr-tam \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create non-root user
RUN groupadd -r tamilocr && useradd -r -g tamilocr -d /app -s /sbin/nologin tamilocr

WORKDIR /app

# Copy pre-built wheels from builder and install
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir --no-compile --no-index --find-links=/wheels tamilocr-backend \
    && rm -rf /wheels

# Copy application code
COPY src/ src/
COPY migrations/ migrations/
COPY alembic.ini .
COPY docker-entrypoint.sh .

RUN chown -R tamilocr:tamilocr /app && chmod +x docker-entrypoint.sh

USER tamilocr

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/v1/live || exit 1

ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["uvicorn", "tamilocr_backend.main:create_app", "--host", "0.0.0.0", "--port", "8000", "--factory", "--workers", "4"]
