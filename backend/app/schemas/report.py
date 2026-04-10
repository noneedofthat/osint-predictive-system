from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID


class ReportGenerateRequest(BaseModel):
    """Request model for generating a report"""
    report_type: Literal["ceo", "technical"] = Field(..., description="Type of report to generate")


class ReportResponse(BaseModel):
    """Response model for report"""
    id: UUID
    repo_id: UUID
    report_type: str
    pdf_path: Optional[str] = None
    json_path: Optional[str] = None
    summary: Optional[str] = None
    generated_at: datetime
    generated_by: Optional[UUID] = None
    
    class Config:
        from_attributes = True


class ReportListResponse(BaseModel):
    """Response model for report list"""
    reports: list[ReportResponse]
    total: int


class ReportGenerateResponse(BaseModel):
    """Response model for report generation trigger"""
    job_id: str
    report_id: UUID
    status: str
    message: str
