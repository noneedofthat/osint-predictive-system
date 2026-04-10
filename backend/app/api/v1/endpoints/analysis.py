from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID, uuid4
from datetime import datetime
import logging

from app.core.auth import get_current_user
from app.db.session import get_db
from app.models.repository import Repository
from app.models.background_job import BackgroundJob
from app.schemas.analysis import (
    AnalysisTriggerRequest,
    AnalysisStatusResponse,
    AnalysisTriggerResponse
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/trigger", response_model=AnalysisTriggerResponse)
async def trigger_analysis(
    request: AnalysisTriggerRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Trigger analysis job for a repository
    
    - **repo_id**: Repository ID to analyze
    - **full_scan**: Whether to perform full scan (true) or incremental update (false)
    
    Returns a job_id that can be used to track the analysis status.
    """
    try:
        # Verify repository exists and belongs to user
        repository = db.query(Repository).filter(
            Repository.id == request.repo_id,
            Repository.owner_id == current_user["id"]
        ).first()
        
        if not repository:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository not found"
            )
        
        # Check if there's already a running job for this repository
        existing_job = db.query(BackgroundJob).filter(
            BackgroundJob.task_name == "analysis_job",
            BackgroundJob.status.in_(["queued", "running"])
        ).filter(
            BackgroundJob.result["repo_id"].astext == str(request.repo_id)
        ).first()
        
        if existing_job:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Analysis already in progress. Job ID: {existing_job.job_id}"
            )
        
        # Create background job record
        job_id = str(uuid4())
        background_job = BackgroundJob(
            job_id=job_id,
            task_name="analysis_job",
            status="queued",
            progress=0,
            result={
                "repo_id": str(request.repo_id),
                "full_scan": request.full_scan
            }
        )
        
        db.add(background_job)
        db.commit()
        
        # TODO: Queue Celery task here when Celery is implemented
        # analysis_job.delay(str(request.repo_id), request.full_scan)
        
        logger.info(f"Analysis job queued: {job_id} for repo {request.repo_id}")
        
        return AnalysisTriggerResponse(
            job_id=job_id,
            status="queued",
            message="Analysis job has been queued successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering analysis: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to trigger analysis"
        )


@router.get("/status/{job_id}", response_model=AnalysisStatusResponse)
async def get_analysis_status(
    job_id: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get the status of an analysis job
    
    - **job_id**: The job ID returned from the trigger endpoint
    
    Returns the current status, progress, and results (if completed).
    """
    try:
        job = db.query(BackgroundJob).filter(
            BackgroundJob.job_id == job_id
        ).first()
        
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )
        
        # Verify the job belongs to a repository owned by the user
        if job.result and "repo_id" in job.result:
            repo_id = UUID(job.result["repo_id"])
            repository = db.query(Repository).filter(
                Repository.id == repo_id,
                Repository.owner_id == current_user["id"]
            ).first()
            
            if not repository:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this job"
                )
        
        return AnalysisStatusResponse(
            job_id=job.job_id,
            status=job.status,
            progress=job.progress,
            started_at=job.created_at,
            completed_at=job.updated_at if job.status in ["completed", "failed"] else None,
            error=job.error,
            result=job.result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving job status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve job status"
        )
