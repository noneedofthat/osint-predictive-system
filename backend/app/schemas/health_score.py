from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID


class ComponentHealthBreakdown(BaseModel):
    """Breakdown of health score components"""
    complexity_score: Optional[float] = None
    churn_score: Optional[float] = None
    test_coverage_score: Optional[float] = None
    ownership_score: Optional[float] = None
    deployment_stability_score: Optional[float] = None


class ComponentHealth(BaseModel):
    """Health score for a component"""
    name: str
    score: float = Field(..., ge=0, le=100)
    breakdown: ComponentHealthBreakdown
    status: Literal["healthy", "warning", "critical"]
    calculated_at: datetime
    
    class Config:
        from_attributes = True


class HealthScoreResponse(BaseModel):
    """Response model for health scores"""
    repo_id: UUID
    overall_score: Optional[float] = Field(None, ge=0, le=100)
    components: list[ComponentHealth]
    last_updated: Optional[datetime] = None


class HealthScoreComponentsResponse(BaseModel):
    """Response model for component-level health scores"""
    repo_id: UUID
    components: list[ComponentHealth]
    total_components: int
