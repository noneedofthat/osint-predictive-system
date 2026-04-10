from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from uuid import UUID, uuid4
from pathlib import Path
import logging

from app.core.auth import get_current_user
from app.db.session import get_db
from app.models.repository import Repository
from app.models.report import Report
from app.models.background_job import BackgroundJob
from app.schemas.report import (
    ReportGenerateRequest,
    ReportResponse,
    ReportListResponse,
    ReportGenerateResponse
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/{repo_id}", response_model=ReportListResponse)
async def list_reports(
    repo_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all reports for a repository
    
    - **repo_id**: Repository ID
    
    Returns a list of all generated reports (CEO and technical).
    """
    try:
        # Verify repository exists and belongs to user
        repository = db.query(Repository).filter(
            Repository.id == repo_id,
            Repository.owner_id == current_user["id"]
        ).first()
        
        if not repository:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository not found"
            )
        
        # Query reports from database
        reports = db.query(Report).filter(
            Report.repo_id == repo_id
        ).order_by(Report.generated_at.desc()).all()
        
        return ReportListResponse(
            reports=[ReportResponse.from_orm(report) for report in reports],
            total=len(reports)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing reports: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve reports"
        )


@router.post("/{repo_id}/generate", response_model=ReportGenerateResponse)
async def generate_report(
    repo_id: UUID,
    request: ReportGenerateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate a new report for a repository
    
    - **repo_id**: Repository ID
    - **report_type**: Type of report (ceo or technical)
    
    This is an asynchronous operation. Returns a job_id to track progress.
    """
    try:
        # Verify repository exists and belongs to user
        repository = db.query(Repository).filter(
            Repository.id == repo_id,
            Repository.owner_id == current_user["id"]
        ).first()
        
        if not repository:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository not found"
            )
        
        # Create report record
        report_id = uuid4()
        new_report = Report(
            id=report_id,
            repo_id=repo_id,
            report_type=request.report_type,
            generated_by=UUID(current_user["id"])
        )
        
        db.add(new_report)
        db.commit()
        
        # Create background job for report generation
        job_id = str(uuid4())
        background_job = BackgroundJob(
            job_id=job_id,
            task_name="report_job",
            status="queued",
            progress=0,
            result={
                "repo_id": str(repo_id),
                "report_id": str(report_id),
                "report_type": request.report_type
            }
        )
        
        db.add(background_job)
        db.commit()
        
        # TODO: Queue Celery task here when Celery is implemented
        # report_job.delay(str(repo_id), str(report_id), request.report_type)
        
        logger.info(f"Report generation job queued: {job_id} for repo {repo_id}")
        
        return ReportGenerateResponse(
            job_id=job_id,
            report_id=report_id,
            status="queued",
            message=f"{request.report_type.upper()} report generation has been queued"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating report: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate report"
        )


@router.get("/{report_id}/download")
async def download_report(
    report_id: UUID,
    format: str = "pdf",
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Download a generated report
    
    - **report_id**: Report ID
    - **format**: Download format (pdf or json)
    
    Returns the report file for download.
    """
    try:
        # Query report from database
        report = db.query(Report).filter(
            Report.id == report_id
        ).first()
        
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )
        
        # Verify the report belongs to a repository owned by the user
        repository = db.query(Repository).filter(
            Repository.id == report.repo_id,
            Repository.owner_id == current_user["id"]
        ).first()
        
        if not repository:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this report"
            )
        
        # Get file path based on format
        if format == "pdf":
            file_path = report.pdf_path
            media_type = "application/pdf"
            filename = f"report_{report_id}.pdf"
        elif format == "json":
            file_path = report.json_path
            media_type = "application/json"
            filename = f"report_{report_id}.json"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid format. Use 'pdf' or 'json'"
            )
        
        if not file_path:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report {format.upper()} file not available"
            )
        
        # Check if file exists
        file_path_obj = Path(file_path)
        if not file_path_obj.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report file not found on disk"
            )
        
        return FileResponse(
            path=file_path,
            media_type=media_type,
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download report"
        )
