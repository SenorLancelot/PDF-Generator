"""
Validation utilities for PDF generation requests
"""

import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from urllib.parse import urlparse

from utils.logger import setup_logger

logger = setup_logger(__name__)


@dataclass
class ValidationResult:
    """Result of validation operation"""
    is_valid: bool
    errors: List[str]
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class PDFRequestValidator:
    """Validator for PDF generation requests"""
    
    def __init__(self):
        self.max_data_size = 10 * 1024 * 1024  # 10MB
        self.max_image_size = 5 * 1024 * 1024   # 5MB per image
        self.max_images = 20
        self.allowed_image_formats = ['png', 'jpg', 'jpeg', 'gif', 'bmp']
        
    def validate_request(self, request_data: Dict[str, Any]) -> ValidationResult:
        """
        Validate complete PDF generation request
        
        Args:
            request_data: Request data to validate
            
        Returns:
            ValidationResult: Validation result with errors and warnings
        """
        
        errors = []
        warnings = []
        
        # Validate required fields
        required_fields = ['template_id', 'data']
        for field in required_fields:
            if field not in request_data or request_data[field] is None:
                errors.append(f"Missing required field: {field}")
        
        # Validate template_id
        if 'template_id' in request_data:
            template_validation = self._validate_template_id(request_data['template_id'])
            errors.extend(template_validation.errors)
            warnings.extend(template_validation.warnings)
        
        # Validate data
        if 'data' in request_data:
            data_validation = self._validate_data(request_data['data'])
            errors.extend(data_validation.errors)
            warnings.extend(data_validation.warnings)
        
        # Validate images
        if 'images' in request_data and request_data['images']:
            images_validation = self._validate_images(request_data['images'])
            errors.extend(images_validation.errors)
            warnings.extend(images_validation.warnings)
        
        # Validate webhook URL
        if 'webhook_url' in request_data and request_data['webhook_url']:
            webhook_validation = self._validate_webhook_url(request_data['webhook_url'])
            errors.extend(webhook_validation.errors)
            warnings.extend(webhook_validation.warnings)
        
        # Validate client_id
        if 'client_id' in request_data and request_data['client_id']:
            client_validation = self._validate_client_id(request_data['client_id'])
            errors.extend(client_validation.errors)
            warnings.extend(client_validation.warnings)
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
    
    def _validate_template_id(self, template_id: str) -> ValidationResult:
        """Validate template ID"""
        errors = []
        warnings = []
        
        if not isinstance(template_id, str):
            errors.append("template_id must be a string")
            return ValidationResult(False, errors, warnings)
        
        if not template_id.strip():
            errors.append("template_id cannot be empty")
        
        # Check format (alphanumeric with underscores and hyphens)
        if not re.match(r'^[a-zA-Z0-9_-]+$', template_id):
            errors.append("template_id can only contain letters, numbers, underscores, and hyphens")
        
        if len(template_id) > 50:
            errors.append("template_id cannot exceed 50 characters")
        
        return ValidationResult(len(errors) == 0, errors, warnings)
    
    def _validate_data(self, data: Dict[str, Any]) -> ValidationResult:
        """Validate data payload"""
        errors = []
        warnings = []
        
        if not isinstance(data, dict):
            errors.append("data must be a dictionary/object")
            return ValidationResult(False, errors, warnings)
        
        if not data:
            errors.append("data cannot be empty")
        
        # Check data size (rough estimate)
        try:
            import json
            data_size = len(json.dumps(data).encode('utf-8'))
            if data_size > self.max_data_size:
                errors.append(f"data payload too large: {data_size} bytes (max: {self.max_data_size})")
        except Exception as e:
            warnings.append(f"Could not estimate data size: {str(e)}")
        
        # Validate common required fields based on typical templates
        common_fields = ['participant_name', 'title', 'quiz_title']
        has_name_field = any(field in data for field in common_fields)
        if not has_name_field:
            warnings.append("No participant name or title field found in data")
        
        # Check for potentially problematic values
        self._check_data_values(data, errors, warnings)
        
        return ValidationResult(len(errors) == 0, errors, warnings)
    
    def _check_data_values(self, data: Dict[str, Any], errors: List[str], warnings: List[str], path: str = ""):
        """Recursively check data values for issues"""
        
        for key, value in data.items():
            current_path = f"{path}.{key}" if path else key
            
            if isinstance(value, dict):
                self._check_data_values(value, errors, warnings, current_path)
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, dict):
                        self._check_data_values(item, errors, warnings, f"{current_path}[{i}]")
            elif isinstance(value, str):
                # Check for extremely long strings
                if len(value) > 10000:
                    warnings.append(f"Very long string value in {current_path}: {len(value)} characters")
                
                # Check for potential HTML/script content
                if '<script' in value.lower() or 'javascript:' in value.lower():
                    warnings.append(f"Potential script content detected in {current_path}")
    
    def _validate_images(self, images: Dict[str, str]) -> ValidationResult:
        """Validate images payload"""
        errors = []
        warnings = []
        
        if not isinstance(images, dict):
            errors.append("images must be a dictionary/object")
            return ValidationResult(False, errors, warnings)
        
        if len(images) > self.max_images:
            errors.append(f"Too many images: {len(images)} (max: {self.max_images})")
        
        for key, value in images.items():
            # Validate key
            if not isinstance(key, str) or not key.strip():
                errors.append(f"Invalid image key: {key}")
                continue
            
            # Validate value
            if not isinstance(value, str) or not value.strip():
                errors.append(f"Invalid image value for key: {key}")
                continue
            
            # Check if it's a URL
            if value.startswith('http'):
                url_validation = self._validate_image_url(value)
                if not url_validation.is_valid:
                    errors.extend([f"Image {key}: {error}" for error in url_validation.errors])
            
            # Check if it's base64 data
            elif value.startswith('data:image') or not value.startswith('http'):
                base64_validation = self._validate_base64_image(value, key)
                if not base64_validation.is_valid:
                    errors.extend(base64_validation.errors)
                warnings.extend(base64_validation.warnings)
        
        return ValidationResult(len(errors) == 0, errors, warnings)
    
    def _validate_image_url(self, url: str) -> ValidationResult:
        """Validate image URL"""
        errors = []
        warnings = []
        
        try:
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                errors.append("Invalid URL format")
            
            if parsed.scheme not in ['http', 'https']:
                errors.append("URL must use http or https protocol")
            
            # Check file extension
            path = parsed.path.lower()
            if not any(path.endswith(f'.{fmt}') for fmt in self.allowed_image_formats):
                warnings.append("URL does not end with a recognized image format")
        
        except Exception as e:
            errors.append(f"URL validation error: {str(e)}")
        
        return ValidationResult(len(errors) == 0, errors, warnings)
    
    def _validate_base64_image(self, data: str, key: str) -> ValidationResult:
        """Validate base64 image data"""
        errors = []
        warnings = []
        
        try:
            import base64
            
            # Handle data URL format
            if data.startswith('data:image'):
                if ',' not in data:
                    errors.append(f"Invalid data URL format for image {key}")
                    return ValidationResult(False, errors, warnings)
                
                header, b64_data = data.split(',', 1)
                
                # Check MIME type
                if 'image/' not in header:
                    errors.append(f"Invalid MIME type for image {key}")
            else:
                b64_data = data
            
            # Validate base64
            try:
                decoded = base64.b64decode(b64_data, validate=True)
            except Exception:
                errors.append(f"Invalid base64 data for image {key}")
                return ValidationResult(False, errors, warnings)
            
            # Check size
            if len(decoded) > self.max_image_size:
                errors.append(f"Image {key} too large: {len(decoded)} bytes (max: {self.max_image_size})")
            
            # Basic image format validation
            if not self._is_valid_image_data(decoded):
                warnings.append(f"Image {key} may not be a valid image format")
        
        except Exception as e:
            errors.append(f"Error validating image {key}: {str(e)}")
        
        return ValidationResult(len(errors) == 0, errors, warnings)
    
    def _is_valid_image_data(self, data: bytes) -> bool:
        """Basic check if data looks like image data"""
        
        # Check for common image file signatures
        signatures = [
            b'\x89PNG\r\n\x1a\n',  # PNG
            b'\xff\xd8\xff',       # JPEG
            b'GIF87a',             # GIF87a
            b'GIF89a',             # GIF89a
            b'BM',                 # BMP
        ]
        
        return any(data.startswith(sig) for sig in signatures)
    
    def _validate_webhook_url(self, webhook_url: str) -> ValidationResult:
        """Validate webhook URL"""
        errors = []
        warnings = []
        
        if not isinstance(webhook_url, str):
            errors.append("webhook_url must be a string")
            return ValidationResult(False, errors, warnings)
        
        try:
            parsed = urlparse(webhook_url)
            
            if not parsed.scheme or not parsed.netloc:
                errors.append("Invalid webhook URL format")
            
            if parsed.scheme not in ['http', 'https']:
                errors.append("Webhook URL must use http or https protocol")
            
            if parsed.scheme == 'http':
                warnings.append("Using http for webhook URL is not secure")
        
        except Exception as e:
            errors.append(f"Webhook URL validation error: {str(e)}")
        
        return ValidationResult(len(errors) == 0, errors, warnings)
    
    def _validate_client_id(self, client_id: str) -> ValidationResult:
        """Validate client ID"""
        errors = []
        warnings = []
        
        if not isinstance(client_id, str):
            errors.append("client_id must be a string")
            return ValidationResult(False, errors, warnings)
        
        if not client_id.strip():
            errors.append("client_id cannot be empty")
        
        if len(client_id) > 100:
            errors.append("client_id cannot exceed 100 characters")
        
        # Check format (allow alphanumeric, hyphens, underscores, and dots)
        if not re.match(r'^[a-zA-Z0-9._-]+$', client_id):
            warnings.append("client_id contains special characters that may cause issues")
        
        return ValidationResult(len(errors) == 0, errors, warnings)
