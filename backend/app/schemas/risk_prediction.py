from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID


class RiskComponent(BaseModel):
    """Risk prediction for a component"""
    component_name: str
    risk_score: float = Field(..., ge=0, le=100)
    failure_likelihood: float = Field(..., ge=0, le=100)
    confidence: float = Field(..., ge=0, le=100)
    explanation: str
    contributing_factors: list[str]
    data_sources: list[str]
    predicted_at: datetime
    
    class Config:
        from_attributes = True


class RiskPredictionResponse(BaseModel):
    """Response model for risk predictions"""
    repo_id: UUID
    overall_risk_level: Literal["low", "medium", "high", "critical"]
    top_risks: list[RiskComponent]
    total_components_analyzed: int
    last_updated: Optional[datetime] = None


class TopRisksResponse(BaseModel):
    """Response model for top 10 risks"""
    repo_id: UUID
    top_risks: list[RiskComponent]
    overall_risk_level: Literal["low", "medium", "high", "critical"]
