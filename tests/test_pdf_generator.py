"""
Tests for PDF Generator Service
"""

import pytest
import json
import base64
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from services.pdf_generator import PDFGeneratorService
from utils.validators import PDFRequestValidator, ValidationResult


class TestPDFGeneratorService:
    """Test PDF Generator Service"""
    
    @pytest.fixture
    def pdf_service(self):
        return PDFGeneratorService()
    
    @pytest.fixture
    def sample_data(self):
        return {
            'participant_name': 'John Doe',
            'assessment_date': '2024-01-15',
            'title': 'Psychology Assessment Report',
            'results': {
                'personality_type': 'INTJ',
                'score': 85,
                'recommendations': ['Focus on teamwork', 'Develop communication skills']
            }
        }
    
    @pytest.fixture
    def sample_images(self):
        # Create a simple base64 encoded image (1x1 PNG)
        png_data = base64.b64encode(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\tpHYs\x00\x00\x0b\x13\x00\x00\x0b\x13\x01\x00\x9a\x9c\x18\x00\x00\x00\nIDATx\x9cc\xf8\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82').decode()
        return {
            'logo': f'data:image/png;base64,{png_data}',
            'chart': 'https://example.com/chart.png'
        }
    
    def test_get_available_templates(self, pdf_service):
        """Test getting available templates"""
        templates = pdf_service.get_available_templates()
        
        assert isinstance(templates, list)
        assert len(templates) > 0
        
        # Check default templates are present
        template_ids = [t['id'] for t in templates]
        assert 'psychology_report' in template_ids
        assert 'quiz_results' in template_ids
    
    def test_template_exists(self, pdf_service):
        """Test template existence check"""
        assert pdf_service.template_exists('psychology_report')
        assert pdf_service.template_exists('quiz_results')
        assert not pdf_service.template_exists('nonexistent_template')
    
    @patch('services.pdf_generator.requests.get')
    def test_process_images_with_url(self, mock_get, pdf_service):
        """Test processing images from URL"""
        # Mock successful image download
        mock_response = Mock()
        mock_response.content = b'fake_image_data'
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        images = {'logo': 'https://example.com/logo.png'}
        processed = pdf_service.process_images(images)
        
        assert 'logo' in processed
        assert isinstance(processed['logo'], str)
        assert Path(processed['logo']).exists()
    
    def test_process_images_with_base64(self, pdf_service, sample_images):
        """Test processing base64 images"""
        processed = pdf_service.process_images(sample_images)
        
        assert 'logo' in processed
        assert isinstance(processed['logo'], str)
        assert Path(processed['logo']).exists()
    
    def test_generate_pdf_psychology_report(self, pdf_service, sample_data):
        """Test PDF generation for psychology report template"""
        result = pdf_service.generate_pdf(
            template_id='psychology_report',
            data=sample_data,
            job_id='test_job_123'
        )
        
        assert 'content' in result
        assert 'filename' in result
        assert 'size' in result
        assert isinstance(result['content'], bytes)
        assert result['size'] > 0
        assert result['filename'].endswith('.pdf')
    
    def test_generate_pdf_quiz_results(self, pdf_service, sample_data):
        """Test PDF generation for quiz results template"""
        quiz_data = sample_data.copy()
        quiz_data.update({
            'quiz_title': 'Personality Assessment Quiz',
            'score': 85,
            'total_score': 100,
            'completion_date': '2024-01-15'
        })
        
        result = pdf_service.generate_pdf(
            template_id='quiz_results',
            data=quiz_data,
            job_id='test_quiz_456'
        )
        
        assert 'content' in result
        assert isinstance(result['content'], bytes)
        assert result['size'] > 0
    
    def test_generate_pdf_with_images(self, pdf_service, sample_data, sample_images):
        """Test PDF generation with images"""
        processed_images = pdf_service.process_images(sample_images)
        
        result = pdf_service.generate_pdf(
            template_id='psychology_report',
            data=sample_data,
            images=processed_images,
            job_id='test_with_images'
        )
        
        assert 'content' in result
        assert isinstance(result['content'], bytes)
        assert result['size'] > 0
    
    def test_generate_pdf_invalid_template(self, pdf_service, sample_data):
        """Test PDF generation with invalid template"""
        with pytest.raises(ValueError, match="Unknown template"):
            pdf_service.generate_pdf(
                template_id='nonexistent_template',
                data=sample_data
            )


class TestPDFRequestValidator:
    """Test PDF Request Validator"""
    
    @pytest.fixture
    def validator(self):
        return PDFRequestValidator()
    
    @pytest.fixture
    def valid_request(self):
        return {
            'template_id': 'psychology_report',
            'data': {
                'participant_name': 'John Doe',
                'assessment_date': '2024-01-15',
                'results': {'score': 85}
            },
            'webhook_url': 'https://example.com/webhook',
            'client_id': 'client_123'
        }
    
    def test_validate_valid_request(self, validator, valid_request):
        """Test validation of valid request"""
        result = validator.validate_request(valid_request)
        
        assert isinstance(result, ValidationResult)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_missing_required_fields(self, validator):
        """Test validation with missing required fields"""
        invalid_request = {'template_id': 'test'}
        
        result = validator.validate_request(invalid_request)
        
        assert not result.is_valid
        assert 'Missing required field: data' in result.errors
    
    def test_validate_invalid_template_id(self, validator, valid_request):
        """Test validation with invalid template ID"""
        valid_request['template_id'] = 'invalid@template!'
        
        result = validator.validate_request(valid_request)
        
        assert not result.is_valid
        assert any('template_id can only contain' in error for error in result.errors)
    
    def test_validate_invalid_webhook_url(self, validator, valid_request):
        """Test validation with invalid webhook URL"""
        valid_request['webhook_url'] = 'not_a_url'
        
        result = validator.validate_request(valid_request)
        
        assert not result.is_valid
        assert any('Invalid webhook URL format' in error for error in result.errors)
    
    def test_validate_images(self, validator):
        """Test image validation"""
        # Valid base64 image
        png_data = base64.b64encode(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\tpHYs\x00\x00\x0b\x13\x00\x00\x0b\x13\x01\x00\x9a\x9c\x18\x00\x00\x00\nIDATx\x9cc\xf8\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82').decode()
        
        images = {
            'valid_image': f'data:image/png;base64,{png_data}',
            'valid_url': 'https://example.com/image.png'
        }
        
        result = validator._validate_images(images)
        assert result.is_valid
    
    def test_validate_too_many_images(self, validator):
        """Test validation with too many images"""
        images = {f'image_{i}': 'data:image/png;base64,iVBORw0KGgo=' for i in range(25)}
        
        result = validator._validate_images(images)
        
        assert not result.is_valid
        assert any('Too many images' in error for error in result.errors)


@pytest.fixture
def app():
    """Create test Flask app"""
    import os
    os.environ['TESTING'] = 'True'
    
    from app import app
    app.config['TESTING'] = True
    return app


class TestAPIEndpoints:
    """Test API endpoints"""
    
    def test_health_endpoint(self, app):
        """Test health check endpoint"""
        with app.test_client() as client:
            response = client.get('/health')
            
            assert response.status_code == 200
            data = response.get_json()
            assert data['status'] == 'healthy'
    
    def test_templates_endpoint(self, app):
        """Test templates listing endpoint"""
        with app.test_client() as client:
            response = client.get('/templates')
            
            assert response.status_code == 200
            data = response.get_json()
            assert data['status'] == 'success'
            assert 'templates' in data
            assert len(data['templates']) > 0
    
    @patch('tasks.pdf_tasks.generate_pdf_task.delay')
    def test_generate_pdf_endpoint(self, mock_task, app):
        """Test PDF generation endpoint"""
        mock_task.return_value = Mock(id='task_123')
        
        request_data = {
            'template_id': 'psychology_report',
            'data': {
                'participant_name': 'John Doe',
                'assessment_date': '2024-01-15',
                'results': {'score': 85}
            }
        }
        
        with app.test_client() as client:
            response = client.post('/generate-pdf', 
                                 json=request_data,
                                 content_type='application/json')
            
            assert response.status_code == 202
            data = response.get_json()
            assert data['status'] == 'accepted'
            assert 'job_id' in data
            assert 'task_id' in data
    
    def test_generate_pdf_invalid_request(self, app):
        """Test PDF generation with invalid request"""
        request_data = {'invalid': 'data'}
        
        with app.test_client() as client:
            response = client.post('/generate-pdf',
                                 json=request_data,
                                 content_type='application/json')
            
            assert response.status_code == 400
            data = response.get_json()
            assert data['status'] == 'error'
            assert 'errors' in data
