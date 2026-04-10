"""
Celery Tasks for Background Job Processing

This module defines Celery tasks for:
- Repository ingestion
- Full analysis pipeline
- Report generation

Features:
- Job status tracking in database
- Progress updates
- Job prioritization
- Rate limiting
- Automatic retries with exponential backoff
"""

import logging
from uuid import UUID
from datetime import datetime
from functools import wraps

from celery import Celery, Task
from celery.exceptions import MaxRetriesExceededError
from sqlalchemy.orm import Session
from sqlalchemy import and_, func

from app.db.session import SessionLocal
from app.models.background_job import BackgroundJob
from app.models.repository import Repository
from app.services.orchestration_pipeline import OrchestrationPipeline
from app.core.config import settings

logger = logging.getLogger(__name__)

# Initialize Celery app
celery_app = Celery(
    'predictive_platform',
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_time_limit=3600,  # 1 hour hard limit
    task_soft_time_limit=3300,  # 55 minutes soft limit
    worker_prefetch_multiplier=1,  # Disable prefetching for better priority handling
    task_routes={
        'analysis_job': {'queue': 'analysis'},
        'report_job': {'queue': 'reports'},
        'ingestion_job': {'queue': 'ingestion'},
    },
    task_default_priority=5,  # Default priority (0-10, 10 is highest)
)


class JobTask(Task):
    """
    Base task class with automatic job status tracking
    """
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure"""
        db = SessionLocal()
        try:
            job = db.query(BackgroundJob).filter(
                BackgroundJob.job_id == task_id
            ).first()
            
            if job:
                job.status = 'failed'
                job.error = str(exc)
                db.commit()
                
        finally:
            db.close()
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Handle task retry"""
        db = SessionLocal()
        try:
            job = db.query(BackgroundJob).filter(
                BackgroundJob.job_id == task_id
            ).first()
            
            if job:
                job.status = 'retrying'
                job.error = f"Retry due to: {str(exc)}"
                db.commit()
                
        finally:
            db.close()
    
    def on_success(self, retval, task_id, args, kwargs):
        """Handle task success"""
        # Status is already updated in the task itself
        pass


def rate_limit_check(user_id: str, db: Session) -> bool:
    """
    Check if user has exceeded rate limit
    
    Args:
        user_id: User UUID
        db: Database session
        
    Returns:
        True if within rate limit, False if exceeded
    """
    # Count running jobs for this user
    running_jobs = db.query(BackgroundJob).join(
        Repository, BackgroundJob.job_id.contains(str(Repository.owner_id))
    ).filter(
        and_(
            Repository.owner_id == UUID(user_id),
            BackgroundJob.status.in_(['queued', 'running'])
        )
    ).count()
    
    # Max 10 concurrent jobs per user
    MAX_CONCURRENT_JOBS = 10
    
    return running_jobs < MAX_CONCURRENT_JOBS


def get_job_priority(repo_id: str, db: Session) -> int:
    """
    Determine job priority based on repository and user tier
    
    Args:
        repo_id: Repository UUID
        db: Database session
        
    Returns:
        Priority (0-10, 10 is highest)
    """
    # Get repository
    repo = db.query(Repository).filter(
        Repository.id == UUID(repo_id)
    ).first()
    
    if not repo:
        return 5  # Default priority
    
    # In a real implementation, check user tier from Supabase
    # For now, use default priority
    # Premium users would get priority 8-10
    # Regular users get priority 5
    # Free tier gets priority 1-3
    
    return 5  # Default priority


def get_db() -> Session:
    """Get database session"""
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # Don't close here, will be closed in task


@celery_app.task(
    bind=True,
    base=JobTask,
    name='analysis_job',
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 60},
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True
)
def analysis_job(self, repo_id: str, full_scan: bool = False, priority: int = 5):
    """
    Run full analysis pipeline for a repository
    
    Args:
        repo_id: Repository UUID as string
        full_scan: Whether to perform full scan or incremental update
        priority: Job priority (0-10, 10 is highest)
    
    Features:
        - Automatic retries with exponential backoff
        - Progress tracking
        - Rate limiting
        - Job status updates
    """
    db = SessionLocal()
    job_id = self.request.id
    
    try:
        logger.info(f"Starting analysis job {job_id} for repo {repo_id} (priority: {priority})")
        
        # Create or update job status
        job = db.query(BackgroundJob).filter(
            BackgroundJob.job_id == job_id
        ).first()
        
        if not job:
            job = BackgroundJob(
                job_id=job_id,
                task_name='analysis_job',
                status='running',
                progress=0
            )
            db.add(job)
        else:
            job.status = 'running'
            job.progress = 0
        
        db.commit()
        
        # Get repository
        repo = db.query(Repository).filter(
            Repository.id == UUID(repo_id)
        ).first()
        
        if not repo:
            raise ValueError(f"Repository {repo_id} not found")
        
        # Check rate limit
        if not rate_limit_check(str(repo.owner_id), db):
            raise Exception(f"Rate limit exceeded for user {repo.owner_id}")
        
        # Decrypt access token (in real implementation)
        access_token = repo.access_token_encrypted  # TODO: Decrypt
        
        # Update progress: 10%
        job.progress = 10
        db.commit()
        
        # Run orchestration pipeline
        pipeline = OrchestrationPipeline(db)
        
        results = pipeline.run_full_analysis(
            repo_id=UUID(repo_id),
            repo_url=repo.repo_url,
            access_token=access_token,
            full_scan=full_scan
        )
        
        # Update job status to completed
        job.status = 'completed'
        job.progress = 100
        job.result = results
        db.commit()
        
        logger.info(f"Analysis job {job_id} completed successfully")
        
        return results
        
    except MaxRetriesExceededError as e:
        logger.error(f"Analysis job {job_id} failed after max retries: {str(e)}")
        
        if job:
            job.status = 'failed'
            job.error = f"Max retries exceeded: {str(e)}"
            db.commit()
        
        raise
        
    except Exception as e:
        logger.error(f"Analysis job {job_id} failed: {str(e)}", exc_info=True)
        
        # Update job status to failed
        if job:
            job.status = 'failed'
            job.error = str(e)
            db.commit()
        
        # Re-raise to trigger retry
        raise
        
    finally:
        db.close()


@celery_app.task(
    bind=True,
    base=JobTask,
    name='report_job',
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 30},
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True
)
def report_job(self, repo_id: str, report_type: str, priority: int = 5):
    """
    Generate report for a repository
    
    Args:
        repo_id: Repository UUID as string
        report_type: 'ceo' or 'technical'
        priority: Job priority (0-10, 10 is highest)
    
    Features:
        - Automatic retries with exponential backoff
        - Progress tracking
        - Job status updates
    """
    db = SessionLocal()
    job_id = self.request.id
    
    try:
        logger.info(f"Starting report job {job_id} for repo {repo_id}, type: {report_type}")
        
        # Create or update job status
        job = db.query(BackgroundJob).filter(
            BackgroundJob.job_id == job_id
        ).first()
        
        if not job:
            job = BackgroundJob(
                job_id=job_id,
                task_name='report_job',
                status='running',
                progress=0
            )
            db.add(job)
        else:
            job.status = 'running'
            job.progress = 0
        
        db.commit()
        
        # Run report generation
        pipeline = OrchestrationPipeline(db)
        
        # Update progress: 50%
        job.progress = 50
        db.commit()
        
        report_output = pipeline.generate_report(
            repo_id=UUID(repo_id),
            report_type=report_type
        )
        
        # Update job status to completed
        job.status = 'completed'
        job.progress = 100
        job.result = {
            'report_id': str(report_output.report_id),
            'pdf_url': report_output.pdf_url,
            'json_url': report_output.json_url,
            'summary': report_output.summary
        }
        db.commit()
        
        logger.info(f"Report job {job_id} completed successfully")
        
        return job.result
        
    except MaxRetriesExceededError as e:
        logger.error(f"Report job {job_id} failed after max retries: {str(e)}")
        
        if job:
            job.status = 'failed'
            job.error = f"Max retries exceeded: {str(e)}"
            db.commit()
        
        raise
        
    except Exception as e:
        logger.error(f"Report job {job_id} failed: {str(e)}", exc_info=True)
        
        # Update job status to failed
        if job:
            job.status = 'failed'
            job.error = str(e)
            db.commit()
        
        raise
        
    finally:
        db.close()


@celery_app.task(
    bind=True,
    base=JobTask,
    name='ingestion_job',
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 30},
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True
)
def ingestion_job(self, repo_id: str, access_token: str, priority: int = 5):
    """
    Run ingestion for a repository
    
    Args:
        repo_id: Repository UUID as string
        access_token: Repository access token
        priority: Job priority (0-10, 10 is highest)
    
    Features:
        - Automatic retries with exponential backoff
        - Job status updates
    """
    db = SessionLocal()
    job_id = self.request.id
    
    try:
        logger.info(f"Starting ingestion job {job_id} for repo {repo_id}")
        
        # Create or update job status
        job = db.query(BackgroundJob).filter(
            BackgroundJob.job_id == job_id
        ).first()
        
        if not job:
            job = BackgroundJob(
                job_id=job_id,
                task_name='ingestion_job',
                status='running',
                progress=0
            )
            db.add(job)
        else:
            job.status = 'running'
            job.progress = 0
        
        db.commit()
        
        # Get repository
        repo = db.query(Repository).filter(
            Repository.id == UUID(repo_id)
        ).first()
        
        if not repo:
            raise ValueError(f"Repository {repo_id} not found")
        
        # Run ingestion agent
        from app.agents import IngestionAgent, IngestionInput
        
        agent = IngestionAgent(db)
        input_data = IngestionInput(
            repo_id=UUID(repo_id),
            repo_url=repo.repo_url,
            access_token=access_token,
            since_date=repo.last_analyzed_at
        )
        
        result = agent.run(input_data)
        
        # Update job status
        job.status = 'completed'
        job.progress = 100
        job.result = {
            'commits_processed': result.commits_processed,
            'files_analyzed': result.files_analyzed,
            'authors': result.authors
        }
        db.commit()
        
        logger.info(f"Ingestion job {job_id} completed successfully")
        
        return job.result
        
    except MaxRetriesExceededError as e:
        logger.error(f"Ingestion job {job_id} failed after max retries: {str(e)}")
        
        if job:
            job.status = 'failed'
            job.error = f"Max retries exceeded: {str(e)}"
            db.commit()
        
        raise
        
    except Exception as e:
        logger.error(f"Ingestion job {job_id} failed: {str(e)}", exc_info=True)
        
        if job:
            job.status = 'failed'
            job.error = str(e)
            db.commit()
        
        raise
        
    finally:
        db.close()
