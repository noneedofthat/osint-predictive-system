"""
Celery Worker Entry Point

This script starts the Celery worker with proper configuration.

Usage:
    python celery_worker.py

Or with specific queues:
    celery -A celery_worker worker --queues=analysis,reports,ingestion --loglevel=info
"""

import logging
from app.services.celery_tasks import celery_app

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

if __name__ == '__main__':
    logger.info("Starting Celery worker...")
    
    # Start worker
    celery_app.worker_main([
        'worker',
        '--loglevel=info',
        '--queues=analysis,reports,ingestion',
        '--concurrency=4',
        '--max-tasks-per-child=100',
        '--time-limit=3600',
        '--soft-time-limit=3300'
    ])
