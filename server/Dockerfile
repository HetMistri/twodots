# server/Dockerfile
# Multi-stage build for Django API

# Build stage
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install system dependencies for building
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --prefix=/install --no-warn-script-location -r requirements.txt


# Runtime stage
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=server.settings.prod

WORKDIR /app

# Install runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    libmagic1 \
    poppler-utils \
    tesseract-ocr \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser -d /app -s /usr/sbin/nologin appuser

# Copy project files
COPY --chown=appuser:appuser . .

# Create directories for static/media files
RUN mkdir -p /app/staticfiles /app/media /app/logs /app/.cache/huggingface && chown -R appuser:appuser /app

# Create the Celery Beat state directory owned by appuser. Docker initializes a
# fresh named volume from the image path it is mounted at, so this directory (and
# its ownership) seeds new beat_data volumes; without it an empty volume is
# root:root and beat cannot write celerybeat-schedule (EACCES crash loop).
RUN mkdir -p /var/lib/celery && chown appuser:appuser /var/lib/celery

USER appuser

# Gunicorn writes its control socket under HOME; keep it inside the app dir.
ENV HOME=/app

# Expose port
EXPOSE 8000

# Health check. Compose overrides this with the production probe, which adds
# X-Forwarded-Proto: https because SECURE_SSL_REDIRECT is true; without that
# header a plain-HTTP probe gets a 301 to https on the plain-HTTP port.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; req = urllib.request.Request('http://127.0.0.1:8000/healthz', headers={'X-Forwarded-Proto': 'https'}); urllib.request.urlopen(req, timeout=4)" || exit 1

# Default command (overridden in docker-compose)
CMD ["gunicorn", "server.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]