"""
PDF Generation Service - Main Flask Application
Handles PDF generation requests with webhook notifications
"""

import os
import uuid
import logging
from datetime import datetime
from typing import Dict, Any, Optional

from flask import Flask, request, jsonify
from flask_restx import Api, Resource, fields
from pydantic import BaseModel, ValidationError
from dotenv import load_dotenv

from services.pdf_generator import PDFGeneratorService
from services.webhook_service import WebhookService
from tasks.pdf_tasks import generate_pdf_task
from utils.validators import PDFRequestValidator
from utils.logger import setup_logger

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')

# Initialize Flask-RESTX for API documentation
api = Api(
    app,
    version='1.0',
    title='PDF Generation Service API',
    description='A scalable PDF generation service with dynamic templates, webhook notifications, and async processing',
    doc='/docs/',  # Swagger UI will be available at /docs/
    prefix='/api/v1'
)

# Setup logging
logger = setup_logger(__name__)

# Initialize services
pdf_service = PDFGeneratorService()
webhook_service = WebhookService()
validator = PDFRequestValidator()

# API Models for documentation
pdf_request_model = api.model('PDFRequest', {
    'template_id': fields.String(required=True, description='Template identifier', example='psychology_report'),
    'data': fields.Raw(required=True, description='Data to populate the PDF template', example={
        'participant_name': 'John Doe',
        'assessment_date': '2024-01-15',
        'title': 'Psychology Assessment Report',
        'results': {'personality_type': 'INTJ', 'score': 85}
    }),
    'images': fields.Raw(description='Images as base64 or URLs', example={
        'logo': 'data:image/png;base64,iVBORw0KGgo...',
        'chart': 'https://example.com/chart.png'
    }),
    'webhook_url': fields.String(description='URL to receive status notifications', example='https://your-app.com/webhook'),
    'client_id': fields.String(description='Client identifier for tracking', example='client_123'),
    'metadata': fields.Raw(description='Additional metadata')
})

pdf_response_model = api.model('PDFResponse', {
    'status': fields.String(description='Request status', example='accepted'),
    'job_id': fields.String(description='Unique job identifier', example='550e8400-e29b-41d4-a716-446655440000'),
    'task_id': fields.String(description='Celery task identifier', example='celery-task-id'),
    'message': fields.String(description='Status message', example='PDF generation started')
})

status_response_model = api.model('StatusResponse', {
    'job_id': fields.String(description='Job identifier'),
    'status': fields.String(description='Current status', enum=['processing', 'completed', 'failed']),
    'result': fields.Raw(description='Result data or error information'),
    'timestamp': fields.String(description='Response timestamp')
})

template_model = api.model('Template', {
    'id': fields.String(description='Template identifier', example='psychology_report'),
    'name': fields.String(description='Template display name', example='Psychology Assessment Report'),
    'description': fields.String(description='Template description'),
    'version': fields.String(description='Template version', example='1.0'),
    'required_fields': fields.List(fields.String, description='Required data fields'),
    'optional_fields': fields.List(fields.String, description='Optional data fields')
})

templates_response_model = api.model('TemplatesResponse', {
    'status': fields.String(description='Response status', example='success'),
    'templates': fields.List(fields.Nested(template_model), description='Available templates')
})

error_response_model = api.model('ErrorResponse', {
    'status': fields.String(description='Error status', example='error'),
    'message': fields.String(description='Error message'),
    'errors': fields.List(fields.String, description='Detailed error list')
})


class PDFGenerationRequest(BaseModel):
    """Request model for PDF generation"""
    template_id: str
    data: Dict[str, Any]
    images: Optional[Dict[str, str]] = None  # image_key -> base64_data or URL
    webhook_url: Optional[str] = None
    client_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@api.route('/health')
class HealthCheck(Resource):
    def get(self):
        """Health check endpoint"""
        return {
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'service': 'PDF Generation Service'
        }, 200


@api.route('/templates')
class Templates(Resource):
    @api.marshal_with(templates_response_model)
    def get(self):
        """List available PDF templates"""
        try:
            templates = pdf_service.get_available_templates()
            return {
                'status': 'success',
                'templates': templates
            }, 200
        except Exception as e:
            logger.error(f"Error listing templates: {str(e)}")
            api.abort(500, 'Failed to retrieve templates')


@api.route('/generate-pdf')
class GeneratePDF(Resource):
    @api.expect(pdf_request_model, validate=True)
    @api.marshal_with(pdf_response_model)
    @api.response(202, 'PDF generation started')
    @api.response(400, 'Invalid request', error_response_model)
    @api.response(500, 'Internal server error', error_response_model)
    def post(self):
        """Generate PDF - initiates async PDF generation"""
        try:
            # Parse and validate request
            request_data = request.get_json()
            if not request_data:
                api.abort(400, 'No JSON data provided')

            # Validate request structure
            try:
                pdf_request = PDFGenerationRequest(**request_data)
            except ValidationError as e:
                api.abort(400, 'Invalid request format', errors=e.errors())

            # Additional validation
            validation_result = validator.validate_request(pdf_request.model_dump())
            if not validation_result.is_valid:
                logger.error(f"Validation failed. Errors: {validation_result.errors}")
                logger.error(f"Request data: {pdf_request.model_dump()}")
                return {
                    'status': 'error',
                    'message': 'Request validation failed',
                    'errors': validation_result.errors
                }, 400

            # Generate unique job ID
            job_id = str(uuid.uuid4())
            
            # Submit async task
            task = generate_pdf_task.delay(
                job_id=job_id,
                template_id=pdf_request.template_id,
                data=pdf_request.data,
                images=pdf_request.images,
                webhook_url=pdf_request.webhook_url,
                client_id=pdf_request.client_id,
                metadata=pdf_request.metadata
            )

            logger.info(f"PDF generation task submitted: {job_id}, task_id: {task.id}")

            return {
                'status': 'accepted',
                'job_id': job_id,
                'task_id': task.id,
                'message': 'PDF generation started'
            }, 202

        except Exception as e:
            logger.error(f"Error in generate_pdf endpoint: {str(e)}")
            api.abort(500, 'Internal server error')


@api.route('/status/<string:job_id>')
class JobStatus(Resource):
    @api.marshal_with(status_response_model)
    @api.response(200, 'Job status retrieved')
    @api.response(500, 'Failed to retrieve status', error_response_model)
    def get(self, job_id):
        """Get PDF generation job status"""
        try:
            # This would typically query a database or cache
            # For now, we'll use Celery's result backend
            from tasks.celery_app import celery_app
            
            # Find task by job_id (this is simplified - in production you'd store job_id -> task_id mapping)
            task_result = celery_app.AsyncResult(job_id)
            
            if task_result.state == 'PENDING':
                status = 'processing'
                result = None
            elif task_result.state == 'SUCCESS':
                status = 'completed'
                result = task_result.result
            elif task_result.state == 'FAILURE':
                status = 'failed'
                result = {'error': str(task_result.info)}
            else:
                status = task_result.state.lower()
                result = task_result.info

            return {
                'job_id': job_id,
                'status': status,
                'result': result,
                'timestamp': datetime.utcnow().isoformat()
            }, 200

        except Exception as e:
            logger.error(f"Error getting job status: {str(e)}")
            api.abort(500, 'Failed to retrieve job status')


@api.route('/webhook/test')
class WebhookTest(Resource):
    def post(self):
        """Test webhook endpoint for development"""
        data = request.get_json()
        logger.info(f"Webhook test received: {data}")
        return {'status': 'received'}, 200


@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'status': 'error',
        'message': 'Endpoint not found'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({
        'status': 'error',
        'message': 'Internal server error'
    }), 500


if __name__ == '__main__':
    # Development server
    app.run(
        host=os.getenv('FLASK_HOST', '0.0.0.0'),
        port=int(os.getenv('FLASK_PORT', 5000)),
        debug=os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    )
