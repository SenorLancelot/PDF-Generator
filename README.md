# PDF Generation Service

A scalable, production-ready PDF generation service built with Flask, Celery, and Redis. Designed for high-throughput PDF generation with dynamic content, multiple templates, webhook notifications, and horizontal scaling capabilities.

## 🚀 Features

- **Dynamic PDF Generation**: Generate PDFs from JSON data with custom templates
- **Multiple Template Support**: Built-in templates with easy extensibility
- **Image Processing**: Support for base64 images and URL-based images
- **Webhook Integration**: Real-time status notifications via webhooks
- **Horizontal Scaling**: Separate API and worker services for optimal performance
- **Robust Error Handling**: Comprehensive validation, retry logic, and error recovery
- **Production Ready**: Docker containerization, monitoring, and deployment scripts
- **Async Processing**: Non-blocking PDF generation using Celery task queues

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Load Balancer │    │   API Service   │    │  Celery Workers │
│     (Nginx)     │────│    (Flask)      │────│  (PDF Gen)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │                        │
                              │                        │
                       ┌─────────────────┐    ┌─────────────────┐
                       │      Redis      │    │  File Storage   │
                       │  (Message Queue)│    │   (Volumes)     │
                       └─────────────────┘    └─────────────────┘
```

## 📋 Requirements

- Python 3.11+
- Docker & Docker Compose
- Redis
- 2GB+ RAM (recommended for production)

## 🚀 Quick Start

### Development Setup

1. **Clone and Setup**
   ```bash
   cd pdf-generation-service
   conda activate pdf-service
   pip install -r requirements.txt
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start Development Services**
   ```bash
   ./scripts/deploy.sh dev
   ```

4. **Test the API**
   ```bash
   curl http://localhost:5000/health
   ```

### Production Deployment

1. **Deploy Production Stack**
   ```bash
   ./scripts/deploy.sh prod
   ```

2. **Scale Workers**
   ```bash
   ./scripts/deploy.sh scale 5 prod
   ```

3. **Monitor Services**
   ```bash
   ./scripts/deploy.sh status prod
   ```

## 📡 API Reference

### Generate PDF

**POST** `/generate-pdf`

Generate a PDF from template and data.

```json
{
  "template_id": "psychology_report",
  "data": {
    "participant_name": "John Doe",
    "assessment_date": "2024-01-15",
    "title": "Psychology Assessment Report",
    "results": {
      "personality_type": "INTJ",
      "score": 85,
      "recommendations": ["Focus on teamwork"]
    }
  },
  "images": {
    "logo": "data:image/png;base64,iVBORw0KGgo...",
    "chart": "https://example.com/chart.png"
  },
  "webhook_url": "https://your-app.com/webhook",
  "client_id": "client_123"
}
```

**Response:**
```json
{
  "status": "accepted",
  "job_id": "uuid-here",
  "task_id": "celery-task-id",
  "message": "PDF generation started"
}
```

### Check Status

**GET** `/status/{job_id}`

Check the status of a PDF generation job.

**Response:**
```json
{
  "job_id": "uuid-here",
  "status": "completed",
  "result": {
    "pdf_url": "https://your-domain.com/files/job_id/report.pdf",
    "file_size": 245760,
    "generated_at": "2024-01-15T10:30:00Z"
  }
}
```

### List Templates

**GET** `/templates`

Get available PDF templates.

**Response:**
```json
{
  "status": "success",
  "templates": [
    {
      "id": "psychology_report",
      "name": "Psychology Assessment Report",
      "description": "Standard psychology assessment report template",
      "required_fields": ["participant_name", "assessment_date", "results"]
    }
  ]
}
```

## 🎨 Templates

### Built-in Templates

1. **Psychology Report** (`psychology_report`)
   - Participant information
   - Assessment results
   - Recommendations
   - Professional formatting

2. **Quiz Results** (`quiz_results`)
   - Quiz title and score
   - Detailed results
   - Feedback section
   - Completion certificate style

### Custom Templates

Create custom templates by adding JSON configuration files to the `templates/` directory:

```json
{
  "id": "custom_report",
  "name": "Custom Report Template",
  "description": "Custom report for specific use case",
  "version": "1.0",
  "required_fields": ["title", "content"],
  "optional_fields": ["footer", "images"],
  "layout": {
    "sections": [
      {"type": "header", "content": "title"},
      {"type": "body", "content": "content"},
      {"type": "footer", "content": "footer"}
    ]
  }
}
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `FLASK_HOST` | Flask host | `0.0.0.0` |
| `FLASK_PORT` | Flask port | `5000` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `MAX_FILE_AGE_DAYS` | File retention days | `7` |
| `WEBHOOK_TIMEOUT_SECONDS` | Webhook timeout | `30` |

### Scaling Configuration

The service supports horizontal scaling of different components:

- **API Servers**: Handle HTTP requests (lightweight)
- **PDF Workers**: Process PDF generation (CPU intensive)
- **Cleanup Workers**: Handle file maintenance
- **Scheduler**: Manage periodic tasks

## 📊 Monitoring

### Flower Dashboard

Access Celery monitoring at `http://localhost:5555` (development) or configure Flower in production.

### Health Checks

- API Health: `GET /health`
- Worker Health: Built into Docker containers
- Redis Health: Automatic monitoring

### Scaling Monitoring

Use the built-in scaling utility:

```bash
python scripts/scale.py --action monitor --interval 60
```

## 🔄 Webhooks

The service sends webhook notifications for:

- **PDF Generation Started**: `pdf.generation.started`
- **PDF Generation Completed**: `pdf.generation.completed`
- **PDF Generation Failed**: `pdf.generation.failed`
- **Progress Updates**: `pdf.generation.progress`

### Webhook Payload Example

```json
{
  "event": "pdf.generation.completed",
  "job_id": "uuid-here",
  "client_id": "client_123",
  "status": "success",
  "result": {
    "pdf_url": "https://your-domain.com/files/job_id/report.pdf",
    "file_size": 245760,
    "generated_at": "2024-01-15T10:30:00Z"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## 🧪 Testing

Run the test suite:

```bash
# Install test dependencies
pip install pytest pytest-mock

# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html
```

## 🚀 Deployment

### Docker Compose (Recommended)

```bash
# Development
docker-compose up -d

# Production with scaling
docker-compose -f docker-compose.prod.yml up -d
docker-compose -f docker-compose.prod.yml up --scale celery-worker=5 -d
```

### Manual Scaling

```bash
# Scale PDF workers
./scripts/deploy.sh scale 8 prod

# Monitor queue and auto-scale
python scripts/scale.py --action monitor
```

## 🔒 Security

- Input validation and sanitization
- Rate limiting (configurable)
- Secure file handling
- Environment-based configuration
- No hardcoded secrets

## 📈 Performance

### Benchmarks

- **API Response Time**: < 100ms (request acceptance)
- **PDF Generation**: 2-10 seconds (depending on complexity)
- **Throughput**: 100+ PDFs/minute (with 4 workers)
- **Memory Usage**: 512MB per worker (typical)

### Optimization Tips

1. **Scale Workers**: Add more Celery workers for higher throughput
2. **Optimize Templates**: Simpler templates generate faster
3. **Image Optimization**: Compress images before sending
4. **Redis Tuning**: Configure Redis memory policies
5. **Load Balancing**: Use nginx for API load balancing

## 🛠️ Development

### Project Structure

```
pdf-generation-service/
├── app.py                 # Flask API application
├── tasks/                 # Celery tasks and configuration
├── services/              # Core business logic
├── utils/                 # Utilities and helpers
├── templates/             # PDF templates
├── tests/                 # Test suite
├── scripts/               # Deployment and utility scripts
├── docker-compose.yml     # Development environment
├── docker-compose.prod.yml # Production environment
└── Dockerfile             # Multi-stage container build
```

### Adding New Features

1. **New Template**: Add JSON config to `templates/`
2. **New Validation**: Extend `utils/validators.py`
3. **New Service**: Add to `services/` directory
4. **New Task**: Add to `tasks/` directory

## 🐛 Troubleshooting

### Common Issues

1. **Redis Connection Failed**
   ```bash
   # Check Redis status
   docker-compose ps redis
   # Check Redis logs
   docker-compose logs redis
   ```

2. **Worker Not Processing**
   ```bash
   # Check worker logs
   docker-compose logs celery-worker
   # Inspect Celery
   celery -A tasks.celery_app inspect active
   ```

3. **PDF Generation Fails**
   ```bash
   # Check worker logs for specific errors
   docker-compose logs celery-worker | grep ERROR
   ```

4. **High Memory Usage**
   ```bash
   # Monitor resource usage
   docker stats
   # Scale down workers if needed
   ./scripts/deploy.sh scale 2 prod
   ```

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📞 Support

For issues and questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review the logs for error details

---

**Built for scalable, production-ready PDF generation** 🚀
