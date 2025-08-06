"""
PDF Generation Tasks - Celery Tasks for Async PDF Processing
"""

import os
import logging
import traceback
from typing import Dict, Any, Optional
from datetime import datetime

from celery import Task
from celery.exceptions import Retry

from tasks.celery_app import celery_app
from services.pdf_generator import PDFGeneratorService
from services.webhook_service import WebhookService
from utils.logger import setup_logger
from utils.storage import FileStorageService

logger = setup_logger(__name__)


class CallbackTask(Task):
    """Base task class with callbacks"""
    
    def on_success(self, retval, task_id, args, kwargs):
        """Called on task success"""
        logger.info(f"Task {task_id} completed successfully")
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called on task failure"""
        logger.error(f"Task {task_id} failed: {str(exc)}")


@celery_app.task(bind=True, base=CallbackTask, name='tasks.pdf_tasks.generate_pdf_task')
def generate_pdf_task(
    self,
    job_id: str,
    template_id: str,
    data: Dict[str, Any],
    images: Optional[Dict[str, str]] = None,
    webhook_url: Optional[str] = None,
    client_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Generate PDF task - Main PDF generation workflow
    """
    logger.info(f"Starting PDF generation task: {job_id}")
    
    # Initialize services
    pdf_service = PDFGeneratorService()
    webhook_service = WebhookService()
    storage_service = FileStorageService()
    
    try:
        # Update task state
        self.update_state(
            state='PROCESSING',
            meta={
                'job_id': job_id,
                'status': 'processing',
                'message': 'Starting PDF generation',
                'progress': 10
            }
        )
        
        # Validate template exists
        if not pdf_service.template_exists(template_id):
            raise ValueError(f"Template '{template_id}' not found")
        
        # Process images if provided
        processed_images = {}
        if images:
            logger.info(f"Processing {len(images)} images for job {job_id}")
            self.update_state(
                state='PROCESSING',
                meta={
                    'job_id': job_id,
                    'status': 'processing',
                    'message': 'Processing images',
                    'progress': 30
                }
            )
            processed_images = pdf_service.process_images(images)
        
        # Generate PDF
        logger.info(f"Generating PDF for job {job_id} with template {template_id}")
        self.update_state(
            state='PROCESSING',
            meta={
                'job_id': job_id,
                'status': 'processing',
                'message': 'Generating PDF',
                'progress': 60
            }
        )
        
        pdf_result = pdf_service.generate_pdf(
            template_id=template_id,
            data=data,
            images=processed_images,
            job_id=job_id
        )
        
        # Store PDF file
        logger.info(f"Storing PDF file for job {job_id}")
        self.update_state(
            state='PROCESSING',
            meta={
                'job_id': job_id,
                'status': 'processing',
                'message': 'Storing PDF file',
                'progress': 80
            }
        )
        
        file_info = storage_service.store_pdf(
            pdf_content=pdf_result['content'],
            job_id=job_id,
            filename=pdf_result.get('filename', f"{job_id}.pdf")
        )
        
        # Prepare success result
        result = {
            'job_id': job_id,
            'status': 'completed',
            'pdf_url': file_info['url'],
            'file_path': file_info['path'],
            'file_size': file_info['size'],
            'template_id': template_id,
            'generated_at': datetime.utcnow().isoformat(),
            'metadata': metadata or {}
        }
        
        # Send webhook notification if provided
        if webhook_url:
            logger.info(f"Sending success webhook for job {job_id}")
            try:
                webhook_service.send_webhook(
                    url=webhook_url,
                    payload={
                        'event': 'pdf.generation.completed',
                        'job_id': job_id,
                        'client_id': client_id,
                        'result': result,
                        'timestamp': datetime.utcnow().isoformat()
                    }
                )
            except Exception as webhook_error:
                logger.error(f"Webhook notification failed for job {job_id}: {str(webhook_error)}")
                # Don't fail the entire task for webhook errors
        
        logger.info(f"PDF generation completed successfully for job {job_id}")
        return result
        
    except Exception as exc:
        logger.error(f"PDF generation failed for job {job_id}: {str(exc)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Prepare error result
        error_result = {
            'job_id': job_id,
            'status': 'failed',
            'error': str(exc),
            'error_type': type(exc).__name__,
            'failed_at': datetime.utcnow().isoformat(),
            'metadata': metadata or {}
        }
        
        # Send error webhook if provided
        if webhook_url:
            try:
                webhook_service.send_webhook(
                    url=webhook_url,
                    payload={
                        'event': 'pdf.generation.failed',
                        'job_id': job_id,
                        'client_id': client_id,
                        'error': error_result,
                        'timestamp': datetime.utcnow().isoformat()
                    }
                )
            except Exception as webhook_error:
                logger.error(f"Error webhook notification failed for job {job_id}: {str(webhook_error)}")
        
        # Retry logic
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying PDF generation for job {job_id} (attempt {self.request.retries + 1})")
            raise self.retry(
                countdown=60 * (2 ** self.request.retries),  # Exponential backoff
                exc=exc,
                max_retries=3
            )
        
        # Final failure
        self.update_state(
            state='FAILURE',
            meta=error_result
        )
        raise exc


@celery_app.task(name='tasks.pdf_tasks.cleanup_task')
def cleanup_task(job_id: str, file_path: str):
    """
    Cleanup task - Remove temporary files after specified time
    """
    logger.info(f"Starting cleanup task for job {job_id}")
    
    try:
        storage_service = FileStorageService()
        storage_service.cleanup_file(file_path)
        logger.info(f"Cleanup completed for job {job_id}")
        return {'status': 'cleaned', 'job_id': job_id, 'file_path': file_path}
        
    except Exception as exc:
        logger.error(f"Cleanup failed for job {job_id}: {str(exc)}")
        raise exc


@celery_app.task(name='tasks.pdf_tasks.health_check_task')
def health_check_task():
    """
    Health check task for monitoring
    """
    return {
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'worker_id': os.getpid()
    }
