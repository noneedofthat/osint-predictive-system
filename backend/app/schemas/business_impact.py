from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID


class ProjectionData(BaseModel):
    """Financial projection data"""
    days_30: float
    days_60: float
    days_90: float
    confidence_interval: tuple[float, float]


class BusinessConfigRequest(BaseModel):
    """Request model for business configuration"""
    revenue_per_hour: float = Field(..., gt=0, description="Revenue per hour in dollars")
    dev_cost_per_hour: float = Field(..., gt=0, description="Developer cost per hour in dollars")
    opportunity_cost_per_day: float = Field(..., gt=0, description="Opportunity cost per day in dollars")


class BusinessConfigResponse(BaseModel):
    """Response model for business configuration"""
    id: UUID
    repo_id: UUID
    revenue_per_hour: float
    dev_cost_per_hour: float
    opportunity_cost_per_day: float
    updated_at: datetime
    
    class Config:
        from_attributes = True


class BusinessImpactResponse(BaseModel):
    """Response model for business impact analysis"""
    repo_id: UUID
    total_risk_cost: float
    projections: dict[str, ProjectionData]
    recommendations: list[str]
    last_updated: Optional[datetime] = None
