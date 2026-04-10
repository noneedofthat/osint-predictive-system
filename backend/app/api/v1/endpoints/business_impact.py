from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
import logging

from app.core.auth import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.db.redis_client import redis_client
from app.models.repository import Repository
from app.models.business_config import BusinessConfig
from app.models.business_impact import BusinessImpact
from app.schemas.business_impact import (
    BusinessConfigRequest,
    BusinessConfigResponse,
    BusinessImpactResponse,
    ProjectionData
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/{repo_id}", response_model=BusinessImpactResponse)
async def get_business_impact(
    repo_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get business impact analysis for a repository
    
    - **repo_id**: Repository ID
    
    Returns financial projections and cost analysis based on risk predictions.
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
        cache_key = f"impact:{repo_id}"
        cached_data = await redis_client.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Query business impact from database
        business_impact = db.query(BusinessImpact).filter(
            BusinessImpact.repo_id == repo_id
        ).order_by(BusinessImpact.calculated_at.desc()).first()
        
        if not business_impact:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Business impact analysis not available. Please run analysis first."
            )
        
        # Build projections
        projections = {
            "downtime": ProjectionData(
                days_30=business_impact.downtime_cost_30d or 0,
                days_60=business_impact.downtime_cost_60d or 0,
                days_90=business_impact.downtime_cost_90d or 0,
                confidence_interval=(
                    business_impact.confidence_lower or 0,
                    business_impact.confidence_upper or 0
                )
            ),
            "bug_remediation": ProjectionData(
                days_30=business_impact.bug_cost_30d or 0,
                days_60=business_impact.bug_cost_60d or 0,
                days_90=business_impact.bug_cost_90d or 0,
                confidence_interval=(
                    business_impact.confidence_lower or 0,
                    business_impact.confidence_upper or 0
                )
            ),
            "delay": ProjectionData(
                days_30=business_impact.delay_cost_30d or 0,
                days_60=business_impact.delay_cost_60d or 0,
                days_90=business_impact.delay_cost_90d or 0,
                confidence_interval=(
                    business_impact.confidence_lower or 0,
                    business_impact.confidence_upper or 0
                )
            )
        }
        
        # Generate recommendations based on costs
        recommendations = []
        if business_impact.total_risk_cost > 100000:
            recommendations.append("High-priority: Address critical risk components immediately")
        if business_impact.downtime_cost_90d and business_impact.downtime_cost_90d > 50000:
            recommendations.append("Focus on improving deployment stability to reduce downtime costs")
        if business_impact.bug_cost_90d and business_impact.bug_cost_90d > 30000:
            recommendations.append("Increase test coverage for high-risk components")
        if business_impact.delay_cost_90d and business_impact.delay_cost_90d > 20000:
            recommendations.append("Reduce technical debt to minimize project delays")
        
        if not recommendations:
            recommendations.append("Continue monitoring repository health and risk metrics")
        
        response = BusinessImpactResponse(
            repo_id=repo_id,
            total_risk_cost=business_impact.total_risk_cost,
            projections=projections,
            recommendations=recommendations,
            last_updated=business_impact.calculated_at
        )
        
        # Cache the result
        await redis_client.set(
            cache_key,
            response.dict(),
            ttl=settings.CACHE_TTL_BUSINESS_IMPACT
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving business impact: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve business impact"
        )


@router.post("/{repo_id}/configure", response_model=BusinessConfigResponse)
async def configure_business_impact(
    repo_id: UUID,
    request: BusinessConfigRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Configure business parameters for impact calculation
    
    - **repo_id**: Repository ID
    - **revenue_per_hour**: Revenue per hour in dollars
    - **dev_cost_per_hour**: Developer cost per hour in dollars
    - **opportunity_cost_per_day**: Opportunity cost per day in dollars
    
    These parameters are used to calculate financial impact of risks.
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
        
        # Check if config already exists
        existing_config = db.query(BusinessConfig).filter(
            BusinessConfig.repo_id == repo_id
        ).first()
        
        if existing_config:
            # Update existing config
            existing_config.revenue_per_hour = request.revenue_per_hour
            existing_config.dev_cost_per_hour = request.dev_cost_per_hour
            existing_config.opportunity_cost_per_day = request.opportunity_cost_per_day
            db.commit()
            db.refresh(existing_config)
            
            logger.info(f"Business config updated for repo {repo_id}")
            
            # Invalidate business impact cache
            await redis_client.delete(f"impact:{repo_id}")
            
            return existing_config
        else:
            # Create new config
            new_config = BusinessConfig(
                repo_id=repo_id,
                revenue_per_hour=request.revenue_per_hour,
                dev_cost_per_hour=request.dev_cost_per_hour,
                opportunity_cost_per_day=request.opportunity_cost_per_day
            )
            
            db.add(new_config)
            db.commit()
            db.refresh(new_config)
            
            logger.info(f"Business config created for repo {repo_id}")
            
            return new_config
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error configuring business impact: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to configure business impact"
        )
