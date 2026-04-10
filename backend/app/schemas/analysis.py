from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID


class AnalysisTriggerRequest(BaseModel):
    """Request model for triggering analysis"""
    repo_id: UUID = Field(..., description="Repository ID to analyze")
    full_scan: bool = Field(False, description="Whether to perform full scan or incremental")


class AnalysisStatusResponse(BaseModel):
    """Response model for analysis job status"""
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    progress: int = Field(..., ge=0, le=100, description="Progress percentage")
    started_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    result: Optional[dict] = None
    
    class Config:
        from_attributes = True


class AnalysisTriggerResponse(BaseModel):
    """Response model for analysis trigger"""
    job_id: str
    status: str
    message: str
