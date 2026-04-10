from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Literal
import logging

from app.core.auth import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.db.redis_client import redis_client
from app.models.repository import Repository
from app.models.risk_prediction import RiskPrediction
from app.schemas.risk_prediction import (
    RiskPredictionResponse,
    TopRisksResponse,
    RiskComponent
)

router = APIRouter()
logger = logging.getLogger(__name__)


def determine_overall_risk_level(top_risks: list) -> Literal["low", "medium", "high", "critical"]:
    """Determine overall risk level based on top risks"""
    if not top_risks:
        return "low"
    
    avg_risk_score = sum(risk.risk_score for risk in top_risks[:5]) / min(5, len(top_risks))
    
    if avg_risk_score >= 75:
        return "critical"
    elif avg_risk_score >= 50:
        return "high"
    elif avg_risk_score >= 25:
        return "medium"
    else:
        return "low"


@router.get("/{repo_id}", response_model=RiskPredictionResponse)
async def get_risk_predictions(
    repo_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all risk predictions for a repository
    
    - **repo_id**: Repository ID
    
    Returns all risk predictions with overall risk level assessment.
    Cached for 10 minutes for performance.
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
        
        # Try to get from cache
        cache_key = f"risks:{repo_id}"
        cached_data = await redis_client.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Query risk predictions from database
        risk_predictions = db.query(RiskPrediction).filter(
            RiskPrediction.repo_id == repo_id
        ).order_by(RiskPrediction.risk_score.desc()).all()
        
        if not risk_predictions:
            return RiskPredictionResponse(
                repo_id=repo_id,
                overall_risk_level="low",
                top_risks=[],
                total_components_analyzed=0,
                last_updated=repository.last_analyzed_at
            )
        
        # Build risk component list
        risk_components = []
        for prediction in risk_predictions:
            component = RiskComponent(
                component_name=prediction.component_name,
                risk_score=prediction.risk_score,
                failure_likelihood=prediction.failure_likelihood,
                confidence=prediction.confidence,
                explanation=prediction.explanation,
                contributing_factors=prediction.contributing_factors or [],
                data_sources=prediction.data_sources or [],
                predicted_at=prediction.predicted_at
            )
            risk_components.append(component)
        
        # Determine overall risk level
        overall_risk_level = determine_overall_risk_level(risk_components)
        
        # Get the most recent prediction timestamp
        last_updated = risk_predictions[0].predicted_at if risk_predictions else None
        
        response = RiskPredictionResponse(
            repo_id=repo_id,
            overall_risk_level=overall_risk_level,
            top_risks=risk_components,
            total_components_analyzed=len(risk_components),
            last_updated=last_updated
        )
        
        # Cache the result
        await redis_client.set(
            cache_key,
            response.dict(),
            ttl=settings.CACHE_TTL_RISK_PREDICTIONS
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving risk predictions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve risk predictions"
        )


@router.get("/{repo_id}/top-risks", response_model=TopRisksResponse)
async def get_top_risks(
    repo_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get top 10 risky components for a repository
    
    - **repo_id**: Repository ID
    
    Returns the top 10 components with highest risk scores.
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
        
        # Query top 10 risk predictions from database
        risk_predictions = db.query(RiskPrediction).filter(
            RiskPrediction.repo_id == repo_id
        ).order_by(RiskPrediction.risk_score.desc()).limit(10).all()
        
        # Build risk component list
        risk_components = []
        for prediction in risk_predictions:
            component = RiskComponent(
                component_name=prediction.component_name,
                risk_score=prediction.risk_score,
                failure_likelihood=prediction.failure_likelihood,
                confidence=prediction.confidence,
                explanation=prediction.explanation,
                contributing_factors=prediction.contributing_factors or [],
                data_sources=prediction.data_sources or [],
                predicted_at=prediction.predicted_at
            )
            risk_components.append(component)
        
        # Determine overall risk level
        overall_risk_level = determine_overall_risk_level(risk_components)
        
        return TopRisksResponse(
            repo_id=repo_id,
            top_risks=risk_components,
            overall_risk_level=overall_risk_level
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving top risks: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve top risks"
        )
