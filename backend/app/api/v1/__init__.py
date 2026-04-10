from fastapi import APIRouter

from app.api.v1.endpoints import (
    repositories,
    analysis,
    health_scores,
    predictions,
    business_impact,
    reports,
    admin
)

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(repositories.router, prefix="/repositories", tags=["repositories"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
api_router.include_router(health_scores.router, prefix="/health-scores", tags=["health-scores"])
api_router.include_router(predictions.router, prefix="/predictions", tags=["predictions"])
api_router.include_router(business_impact.router, prefix="/business-impact", tags=["business-impact"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
