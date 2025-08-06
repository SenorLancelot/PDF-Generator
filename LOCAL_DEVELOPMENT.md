# Local Development Setup (Without Docker)

This guide shows you how to run the PDF Generation Service locally without Docker for development and testing.

## Prerequisites

- Python 3.11+ (already set up in your conda environment)
- Redis server (can be installed locally or use Docker for just Redis)

## Quick Start

### 1. Install Redis (Option A: Local Installation)

**Windows (using Chocolatey):**
```bash
choco install redis-64
redis-server
```

**Windows (using WSL):**
```bash
wsl
sudo apt update
sudo apt install redis-server
redis-server
```

**Alternative: Use Docker for Redis only:**
```bash
docker run -d -p 6379:6379 --name redis redis:7-alpine
```

### 2. Setup Environment

```bash
# Activate conda environment
conda activate pdf-service

# Copy environment file
cp .env.example .env

# Edit .env file (set REDIS_URL=redis://localhost:6379/0)
```

### 3. Start the Services

You'll need **3 terminal windows**:

**Terminal 1 - Flask API:**
```bash
cd pdf-generation-service
conda activate pdf-service
python app.py
```

**Terminal 2 - Celery Worker:**
```bash
cd pdf-generation-service
conda activate pdf-service
celery -A tasks.celery_app worker --loglevel=info --queues=pdf_generation,cleanup
```

**Terminal 3 - Celery Beat (Optional - for scheduled tasks):**
```bash
cd pdf-generation-service
conda activate pdf-service
celery -A tasks.celery_app beat --loglevel=info
```

### 4. Test the Service

```bash
# Test basic functionality
python test_service.py

# Test API endpoint
curl http://localhost:5000/health
```

## Development Workflow

### Running Tests
```bash
# Install test dependencies
pip install pytest pytest-mock

# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html
```

### API Testing with curl

**Health Check:**
```bash
curl http://localhost:5000/health
```

**List Templates:**
```bash
curl http://localhost:5000/templates
```

**Generate PDF:**
```bash
curl -X POST http://localhost:5000/generate-pdf \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": "psychology_report",
    "data": {
      "participant_name": "John Doe",
      "assessment_date": "2024-01-15",
      "title": "Test Report",
      "results": {"score": 85}
    }
  }'
```

## Environment Variables for Local Development

```bash
# .env file for local development
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
FLASK_DEBUG=True
SECRET_KEY=dev-secret-key-change-in-production

REDIS_URL=redis://localhost:6379/0

LOG_LEVEL=DEBUG
LOG_FILE=logs/pdf_service.log

FILE_BASE_URL=http://localhost:5000/files
MAX_FILE_AGE_DAYS=1  # Shorter for development
MAX_STORAGE_SIZE_MB=100
```
