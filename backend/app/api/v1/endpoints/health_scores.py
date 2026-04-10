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
from app.models.health_score import HealthScore
from app.schemas.health_score import (
    HealthScoreResponse,
    HealthScoreComponentsResponse,
    ComponentHealth,
    ComponentHealthBreakdown
)

router = APIRouter()
logger = logging.getLogger(__name__)


def determine_status(score: float) -> Literal["healthy", "warning", "critical"]:
    """Determine health status based on score"""
    if score >= 70:
        return "healthy"
    elif score >= 40:
        return "warning"
    else:
        return "critical"


@router.get("/{repo_id}", response_model=HealthScoreResponse)
async def get_health_scores(
    repo_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get overall health score and component breakdown for a repository
    
    - **repo_id**: Repository ID
    
    Returns the overall health score and detailed component-level scores.
    Cached for 5 minutes for performance.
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
        cache_key = f"health:{repo_id}"
        cached_data = await redis_client.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Query health scores from database
        health_scores = db.query(HealthScore).filter(
            HealthScore.repo_id == repo_id
        ).order_by(HealthScore.calculated_at.desc()).all()
        
        if not health_scores:
            return HealthScoreResponse(
                repo_id=repo_id,
                overall_score=repository.health_score,
                components=[],
                last_updated=repository.last_analyzed_at
            )
        
        # Build component health list
        components = []
        for score in health_scores:
            breakdown = ComponentHealthBreakdown(
                complexity_score=score.complexity_score,
                churn_score=score.churn_score,
                test_coverage_score=score.test_coverage_score,
                ownership_score=score.ownership_score,
                deployment_stability_score=score.deployment_stability_score
            )
            
            component = ComponentHealth(
                name=score.component_name,
                score=score.score,
                breakdown=breakdown,
                status=determine_status(score.score),
                calculated_at=score.calculated_at
            )
            components.append(component)
        
        # Get the most recent overall score
        last_updated = health_scores[0].calculated_at if health_scores else None
        
        response = HealthScoreResponse(
            repo_id=repo_id,
            overall_score=repository.health_score,
            components=components,
            last_updated=last_updated
        )
        
        # Cache the result
        await redis_client.set(
            cache_key,
            response.dict(),
            ttl=settings.CACHE_TTL_HEALTH_SCORE
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving health scores: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve health scores"
        )


@router.get("/{repo_id}/components", response_model=HealthScoreComponentsResponse)
async def get_health_score_components(
    repo_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get component-level health score breakdown
    
    - **repo_id**: Repository ID
    
    Returns detailed health scores for each component/module in the repository.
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
        
        # Query health scores from database
        health_scores = db.query(HealthScore).filter(
            HealthScore.repo_id == repo_id
        ).order_by(HealthScore.score.asc()).all()  # Order by score ascending (worst first)
        
        # Build component health list
        components = []
        for score in health_scores:
            breakdown = ComponentHealthBreakdown(
                complexity_score=score.complexity_score,
                churn_score=score.churn_score,
                test_coverage_score=score.test_coverage_score,
                ownership_score=score.ownership_score,
                deployment_stability_score=score.deployment_stability_score
            )
            
            component = ComponentHealth(
                name=score.component_name,
                score=score.score,
                breakdown=breakdown,
                status=determine_status(score.score),
                calculated_at=score.calculated_at
            )
            components.append(component)
        
        return HealthScoreComponentsResponse(
            repo_id=repo_id,
            components=components,
            total_components=len(components)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving component health scores: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve component health scores"
        )
