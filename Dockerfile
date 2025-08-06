# Base image with common dependencies
FROM python:3.11-slim as base

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libffi-dev \
    libssl-dev \
    libxml2-dev \
    libxslt1-dev \
    libjpeg-dev \
    libpng-dev \
    zlib1g-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p logs output temp templates

# Set environment variables
ENV PYTHONPATH=/app
ENV FLASK_APP=app.py

# API Service - Lightweight Flask API
FROM base as api

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Run API server with optimized settings for API-only workload
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "3", "--worker-class", "sync", "--timeout", "60", "--max-requests", "1000", "--max-requests-jitter", "100", "app:app"]

# Worker Service - Heavy PDF processing
FROM base as worker

# Health check for workers
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD celery -A tasks.celery_app inspect ping || exit 1

# Default worker command (can be overridden in docker-compose)
CMD ["celery", "-A", "tasks.celery_app", "worker", "--loglevel=info", "--queues=pdf_generation"]

# Scheduler Service - Celery Beat
FROM base as scheduler

# Health check for scheduler
HEALTHCHECK --interval=60s --timeout=10s --start-period=10s --retries=3 \
    CMD pgrep -f "celery.*beat" || exit 1

# Run Celery Beat
CMD ["celery", "-A", "tasks.celery_app", "beat", "--loglevel=info"]

# Monitor Service - Flower for Celery monitoring
FROM base as monitor

# Install flower
RUN pip install --no-cache-dir flower

# Expose Flower port
EXPOSE 5555

# Health check for Flower
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5555 || exit 1

# Run Flower
CMD ["celery", "-A", "tasks.celery_app", "flower", "--port=5555"]
