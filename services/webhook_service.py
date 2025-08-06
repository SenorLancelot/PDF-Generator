"""
Webhook Service - Handle webhook notifications for PDF generation status
"""

import requests
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import json

from utils.logger import setup_logger

logger = setup_logger(__name__)


class WebhookService:
    """Service for sending webhook notifications"""
    
    def __init__(self, timeout: int = 30, max_retries: int = 3):
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        
        # Set default headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'PDF-Generation-Service/1.0'
        })
    
    def send_webhook(
        self,
        url: str,
        payload: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
        retry_count: int = 0
    ) -> bool:
        """
        Send webhook notification with retry logic
        
        Args:
            url: Webhook URL to send to
            payload: Data to send
            headers: Additional headers
            retry_count: Current retry attempt
            
        Returns:
            bool: True if successful, False otherwise
        """
        
        try:
            # Prepare headers
            request_headers = self.session.headers.copy()
            if headers:
                request_headers.update(headers)
            
            # Add timestamp if not present
            if 'timestamp' not in payload:
                payload['timestamp'] = datetime.utcnow().isoformat()
            
            # Add webhook metadata
            payload['webhook_metadata'] = {
                'attempt': retry_count + 1,
                'max_retries': self.max_retries,
                'sent_at': datetime.utcnow().isoformat()
            }
            
            logger.info(f"Sending webhook to {url} (attempt {retry_count + 1})")
            
            # Send request
            response = self.session.post(
                url,
                json=payload,
                headers=request_headers,
                timeout=self.timeout
            )
            
            # Check response
            response.raise_for_status()
            
            logger.info(f"Webhook sent successfully to {url}")
            return True
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Webhook request failed to {url}: {str(e)}")
            
            # Retry logic
            if retry_count < self.max_retries:
                logger.info(f"Retrying webhook to {url} (attempt {retry_count + 2})")
                return self.send_webhook(url, payload, headers, retry_count + 1)
            else:
                logger.error(f"Webhook failed after {self.max_retries + 1} attempts to {url}")
                return False
                
        except Exception as e:
            logger.error(f"Unexpected error sending webhook to {url}: {str(e)}")
            return False
    
    def send_success_webhook(
        self,
        url: str,
        job_id: str,
        result: Dict[str, Any],
        client_id: Optional[str] = None
    ) -> bool:
        """Send success webhook notification"""
        
        payload = {
            'event': 'pdf.generation.completed',
            'job_id': job_id,
            'client_id': client_id,
            'status': 'success',
            'result': result
        }
        
        return self.send_webhook(url, payload)
    
    def send_failure_webhook(
        self,
        url: str,
        job_id: str,
        error: str,
        error_type: str,
        client_id: Optional[str] = None
    ) -> bool:
        """Send failure webhook notification"""
        
        payload = {
            'event': 'pdf.generation.failed',
            'job_id': job_id,
            'client_id': client_id,
            'status': 'failed',
            'error': {
                'message': error,
                'type': error_type,
                'timestamp': datetime.utcnow().isoformat()
            }
        }
        
        return self.send_webhook(url, payload)
    
    def send_progress_webhook(
        self,
        url: str,
        job_id: str,
        progress: int,
        message: str,
        client_id: Optional[str] = None
    ) -> bool:
        """Send progress webhook notification"""
        
        payload = {
            'event': 'pdf.generation.progress',
            'job_id': job_id,
            'client_id': client_id,
            'status': 'processing',
            'progress': {
                'percentage': progress,
                'message': message,
                'timestamp': datetime.utcnow().isoformat()
            }
        }
        
        return self.send_webhook(url, payload)
    
    def validate_webhook_url(self, url: str) -> bool:
        """
        Validate webhook URL by sending a test ping
        
        Args:
            url: URL to validate
            
        Returns:
            bool: True if URL is valid and reachable
        """
        
        try:
            test_payload = {
                'event': 'webhook.test',
                'message': 'This is a test webhook from PDF Generation Service',
                'timestamp': datetime.utcnow().isoformat()
            }
            
            response = self.session.post(
                url,
                json=test_payload,
                timeout=10  # Shorter timeout for validation
            )
            
            # Accept any 2xx status code
            return 200 <= response.status_code < 300
            
        except Exception as e:
            logger.error(f"Webhook URL validation failed for {url}: {str(e)}")
            return False
