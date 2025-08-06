"""
Celery Application Configuration
"""

import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

# Create Celery instance
celery_app = Celery('pdf_generation_service')

# Configuration
celery_app.conf.update(
    broker_url=os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
    result_backend=os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_disable_rate_limits=False,
    worker_pool='solo',  # Use solo pool for Windows compatibility
    task_default_retry_delay=60,  # 1 minute
    task_max_retries=3,
    task_routes={
        'tasks.pdf_tasks.generate_pdf_task': {'queue': 'pdf_generation'},
        'tasks.pdf_tasks.cleanup_task': {'queue': 'cleanup'},
    }
)

# Import tasks explicitly to ensure registration
from tasks import pdf_tasks

# Auto-discover tasks
celery_app.autodiscover_tasks(['tasks'])

if __name__ == '__main__':
    celery_app.start()
