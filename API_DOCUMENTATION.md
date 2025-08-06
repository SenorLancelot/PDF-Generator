# PDF Generation Service - API Documentation

## Overview

The PDF Generation Service provides a RESTful API for generating PDFs from structured data using predefined templates. The service supports async processing, webhook notifications, and horizontal scaling.

**Base URL**: `http://localhost:5000` (development) or your deployed domain
**API Version**: v1
**Swagger UI**: Available at `/docs/` when Flask-RESTX is installed

## Authentication

Currently, no authentication is required. In production, you should implement API keys or OAuth.

## Endpoints

### 1. Health Check

**GET** `/health`

Check if the service is running and healthy.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "service": "PDF Generation Service"
}
```

**Example:**
```bash
curl http://localhost:5000/health
```

---

### 2. List Templates

**GET** `/templates`

Get all available PDF templates with their requirements.

**Response:**
```json
{
  "status": "success",
  "templates": [
    {
      "id": "psychology_report",
      "name": "Psychology Assessment Report",
      "description": "Standard psychology assessment report template",
      "version": "1.0",
      "required_fields": ["participant_name", "assessment_date", "results"],
      "optional_fields": ["assessor_name", "recommendations", "notes"]
    },
    {
      "id": "quiz_results",
      "name": "Quiz Results Report", 
      "description": "General quiz results report template",
      "version": "1.0",
      "required_fields": ["participant_name", "quiz_title", "score", "results"],
      "optional_fields": ["completion_date", "feedback", "recommendations"]
    }
  ]
}
```

**Example:**
```bash
curl http://localhost:5000/templates
```

---

### 3. Generate PDF

**POST** `/generate-pdf`

Generate a PDF asynchronously. Returns immediately with a job ID.

**Request Body:**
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
      "strengths": ["Analytical thinking", "Strategic planning"],
      "recommendations": ["Focus on teamwork", "Develop communication skills"]
    },
    "assessor_name": "Dr. Jane Smith",
    "footer_info": "Confidential Assessment Report"
  },
  "images": {
    "logo": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
    "chart": "https://example.com/chart.png"
  },
  "webhook_url": "https://your-app.com/webhook",
  "client_id": "client_123",
  "metadata": {
    "user_id": "user_456",
    "session_id": "session_789"
  }
}
```

**Response (202 Accepted):**
```json
{
  "status": "accepted",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": "celery-task-id-here",
  "message": "PDF generation started"
}
```

**Field Descriptions:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `template_id` | string | Yes | Template identifier (psychology_report, quiz_results) |
| `data` | object | Yes | Data to populate the PDF template |
| `images` | object | No | Images as base64 data URLs or HTTP URLs |
| `webhook_url` | string | No | URL to receive status notifications |
| `client_id` | string | No | Client identifier for tracking |
| `metadata` | object | No | Additional metadata for your use |

**Example:**
```bash
curl -X POST http://localhost:5000/generate-pdf \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": "psychology_report",
    "data": {
      "participant_name": "John Doe",
      "assessment_date": "2024-01-15",
      "results": {"score": 85}
    },
    "webhook_url": "https://your-app.com/webhook"
  }'
```

---

### 4. Check Job Status

**GET** `/status/{job_id}`

Check the status of a PDF generation job.

**Parameters:**
- `job_id` (path): The job ID returned from the generate-pdf endpoint

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "result": {
    "pdf_url": "http://localhost:5000/files/550e8400-e29b-41d4-a716-446655440000/psychology_report_550e8400-e29b-41d4-a716-446655440000.pdf",
    "file_path": "/app/output/550e8400-e29b-41d4-a716-446655440000/psychology_report_550e8400-e29b-41d4-a716-446655440000.pdf",
    "file_size": 245760,
    "template_id": "psychology_report",
    "generated_at": "2024-01-15T10:30:00.000Z",
    "metadata": {}
  },
  "timestamp": "2024-01-15T10:30:05.000Z"
}
```

**Status Values:**
- `processing`: PDF is being generated
- `completed`: PDF generation successful
- `failed`: PDF generation failed

**Example:**
```bash
curl http://localhost:5000/status/550e8400-e29b-41d4-a716-446655440000
```

---

### 5. Webhook Test

**POST** `/webhook/test`

Test endpoint for webhook development. Logs received data.

**Request Body:** Any JSON data

**Response:**
```json
{
  "status": "received"
}
```

**Example:**
```bash
curl -X POST http://localhost:5000/webhook/test \
  -H "Content-Type: application/json" \
  -d '{"test": "data"}'
```

## Template Data Requirements

### Psychology Report Template (`psychology_report`)

**Required Fields:**
- `participant_name`: string - Name of the person assessed
- `assessment_date`: string - Date of assessment (YYYY-MM-DD format)
- `results`: object - Assessment results

**Optional Fields:**
- `title`: string - Report title (defaults to "Psychology Assessment Report")
- `assessor_name`: string - Name of the assessor
- `recommendations`: array/string - Recommendations or feedback
- `footer_info`: string - Footer text

**Example Data:**
```json
{
  "participant_name": "Alice Johnson",
  "assessment_date": "2024-01-15",
  "title": "Personality Assessment Report",
  "results": {
    "personality_type": "ENFP",
    "score": 92,
    "strengths": ["Creative", "Enthusiastic", "People-oriented"],
    "areas_for_growth": ["Time management", "Attention to detail"]
  },
  "assessor_name": "Dr. Sarah Wilson",
  "recommendations": [
    "Consider leadership roles that leverage creativity",
    "Focus on developing organizational systems",
    "Seek collaborative work environments"
  ]
}
```

### Quiz Results Template (`quiz_results`)

**Required Fields:**
- `participant_name`: string - Name of quiz taker
- `quiz_title`: string - Title of the quiz
- `score`: number - Quiz score
- `results`: object - Detailed results

**Optional Fields:**
- `completion_date`: string - Date quiz was completed
- `total_score`: number - Maximum possible score
- `feedback`: string - Personalized feedback
- `recommendations`: array/string - Recommendations

**Example Data:**
```json
{
  "participant_name": "Bob Smith",
  "quiz_title": "Leadership Style Assessment",
  "completion_date": "2024-01-15",
  "score": 78,
  "total_score": 100,
  "results": {
    "leadership_style": "Democratic",
    "key_traits": ["Collaborative", "Decisive", "Empathetic"],
    "improvement_areas": ["Delegation", "Strategic thinking"]
  },
  "feedback": "Your democratic leadership style is well-suited for team environments where collaboration and consensus-building are valued."
}
```

## Image Handling

The service supports images in two formats:

### 1. Base64 Data URLs
```json
{
  "images": {
    "logo": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
  }
}
```

### 2. HTTP URLs
```json
{
  "images": {
    "chart": "https://example.com/chart.png",
    "signature": "https://cdn.example.com/signatures/john_doe.png"
  }
}
```

**Supported Formats:** PNG, JPEG, GIF, BMP
**Size Limits:** 5MB per image, 20 images maximum per request

## Webhooks

When you provide a `webhook_url`, the service will send HTTP POST notifications to that URL.

### Webhook Events

#### 1. PDF Generation Completed
```json
{
  "event": "pdf.generation.completed",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "client_id": "client_123",
  "status": "success",
  "result": {
    "pdf_url": "http://localhost:5000/files/550e8400-e29b-41d4-a716-446655440000/report.pdf",
    "file_size": 245760,
    "generated_at": "2024-01-15T10:30:00.000Z"
  },
  "timestamp": "2024-01-15T10:30:00.000Z",
  "webhook_metadata": {
    "attempt": 1,
    "max_retries": 3,
    "sent_at": "2024-01-15T10:30:00.000Z"
  }
}
```

#### 2. PDF Generation Failed
```json
{
  "event": "pdf.generation.failed",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "client_id": "client_123",
  "status": "failed",
  "error": {
    "message": "Template 'invalid_template' not found",
    "type": "ValueError",
    "timestamp": "2024-01-15T10:30:00.000Z"
  },
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

#### 3. Progress Updates (Optional)
```json
{
  "event": "pdf.generation.progress",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "client_id": "client_123",
  "status": "processing",
  "progress": {
    "percentage": 60,
    "message": "Generating PDF",
    "timestamp": "2024-01-15T10:29:45.000Z"
  },
  "timestamp": "2024-01-15T10:29:45.000Z"
}
```

### Webhook Requirements

Your webhook endpoint should:
- Accept HTTP POST requests
- Return a 2xx status code (200-299)
- Respond within 30 seconds
- Handle retries (we retry up to 3 times with exponential backoff)

## Error Handling

### HTTP Status Codes

- **200 OK**: Request successful
- **202 Accepted**: PDF generation started (async)
- **400 Bad Request**: Invalid request data
- **404 Not Found**: Endpoint not found
- **500 Internal Server Error**: Server error

### Error Response Format

```json
{
  "status": "error",
  "message": "Request validation failed",
  "errors": [
    "Missing required field: participant_name",
    "Invalid template_id: must contain only letters, numbers, underscores, and hyphens"
  ]
}
```

## Rate Limits

- **Default**: 60 requests per minute per IP
- **Burst**: Up to 10 concurrent requests
- **PDF Generation**: Limited by worker capacity

## Examples

### Complete Python Example

```python
import requests
import time

# 1. Generate PDF
response = requests.post('http://localhost:5000/generate-pdf', json={
    "template_id": "psychology_report",
    "data": {
        "participant_name": "Alice Johnson",
        "assessment_date": "2024-01-15",
        "results": {"personality_type": "ENFP", "score": 92}
    },
    "webhook_url": "https://your-app.com/webhook"
})

if response.status_code == 202:
    job_data = response.json()
    job_id = job_data['job_id']
    print(f"PDF generation started: {job_id}")
    
    # 2. Poll for status (alternative to webhooks)
    while True:
        status_response = requests.get(f'http://localhost:5000/status/{job_id}')
        status_data = status_response.json()
        
        if status_data['status'] == 'completed':
            print(f"PDF ready: {status_data['result']['pdf_url']}")
            break
        elif status_data['status'] == 'failed':
            print(f"PDF generation failed: {status_data['result']['error']}")
            break
        else:
            print("Still processing...")
            time.sleep(2)
else:
    print(f"Error: {response.json()}")
```

### JavaScript/Node.js Example

```javascript
const axios = require('axios');

async function generatePDF() {
  try {
    // Generate PDF
    const response = await axios.post('http://localhost:5000/generate-pdf', {
      template_id: 'quiz_results',
      data: {
        participant_name: 'Bob Smith',
        quiz_title: 'Leadership Assessment',
        score: 78,
        results: { leadership_style: 'Democratic' }
      },
      webhook_url: 'https://your-app.com/webhook'
    });
    
    console.log('PDF generation started:', response.data.job_id);
    return response.data.job_id;
    
  } catch (error) {
    console.error('Error:', error.response.data);
  }
}

// Webhook handler (Express.js)
app.post('/webhook', (req, res) => {
  const { event, job_id, status, result } = req.body;
  
  if (event === 'pdf.generation.completed') {
    console.log(`PDF ready for job ${job_id}: ${result.pdf_url}`);
    // Update database, notify user, etc.
  } else if (event === 'pdf.generation.failed') {
    console.error(`PDF failed for job ${job_id}: ${result.error.message}`);
  }
  
  res.json({ status: 'received' });
});
```

## Testing

### Using curl

```bash
# List templates
curl http://localhost:5000/templates

# Generate PDF
curl -X POST http://localhost:5000/generate-pdf \
  -H "Content-Type: application/json" \
  -d '{
    "template_id": "psychology_report",
    "data": {
      "participant_name": "Test User",
      "assessment_date": "2024-01-15",
      "results": {"score": 85}
    }
  }'

# Check status (replace with actual job_id)
curl http://localhost:5000/status/your-job-id-here
```

### Using Postman

1. Import the collection from `/docs/` (when Swagger is available)
2. Set base URL to `http://localhost:5000`
3. Use the provided examples

### Webhook Testing

Use [webhook.site](https://webhook.site) for testing:

1. Go to https://webhook.site
2. Copy your unique URL
3. Use it as the `webhook_url` in your requests
4. Watch the webhook notifications arrive in real-time

## Production Considerations

1. **Authentication**: Implement API keys or OAuth
2. **Rate Limiting**: Configure appropriate limits
3. **File Storage**: Use cloud storage (S3, etc.) instead of local files
4. **Monitoring**: Set up logging and metrics
5. **Scaling**: Use the provided Docker Compose production setup
6. **Security**: Use HTTPS, validate all inputs, sanitize data
