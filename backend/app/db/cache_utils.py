from typing import Optional
from uuid import UUID
from app.db.redis_client import redis_client
from app.core.config import settings


class CacheKeys:
    """Cache key generation utilities"""
    
    @staticmethod
    def health_score(repo_id: UUID) -> str:
        """Generate cache key for health score"""
        return f"health:{repo_id}"
    
    @staticmethod
    def risk_predictions(repo_id: UUID) -> str:
        """Generate cache key for risk predictions"""
        return f"risks:{repo_id}"
    
    @staticmethod
    def business_impact(repo_id: UUID) -> str:
        """Generate cache key for business impact"""
        return f"impact:{repo_id}"
    
    @staticmethod
    def repository_list(user_id: UUID) -> str:
        """Generate cache key for repository list"""
        return f"repos:user:{user_id}"
    
    @staticmethod
    def job_status(job_id: str) -> str:
        """Generate cache key for job status"""
        return f"job:{job_id}"
    
    @staticmethod
    def component_health(repo_id: UUID, component_name: str) -> str:
        """Generate cache key for component health"""
        return f"health:{repo_id}:component:{component_name}"
    
    @staticmethod
    def top_risks(repo_id: UUID) -> str:
        """Generate cache key for top risks"""
        return f"risks:{repo_id}:top"


class CacheTTL:
    """Cache TTL settings"""
    
    HEALTH_SCORE = settings.CACHE_TTL_HEALTH_SCORE  # 5 minutes
    RISK_PREDICTIONS = settings.CACHE_TTL_RISK_PREDICTIONS  # 10 minutes
    BUSINESS_IMPACT = settings.CACHE_TTL_BUSINESS_IMPACT  # 10 minutes
    REPOSITORY_LIST = 60  # 1 minute
    JOB_STATUS = 3600  # 1 hour
    COMPONENT_HEALTH = 300  # 5 minutes
    TOP_RISKS = 600  # 10 minutes


async def get_cached(key: str) -> Optional[dict]:
    """
    Get value from cache
    
    Args:
        key: Cache key
        
    Returns:
        Cached value or None if not found
    """
    return await redis_client.get(key)


async def set_cached(key: str, value: dict, ttl: int) -> None:
    """
    Set value in cache with TTL
    
    Args:
        key: Cache key
        value: Value to cache
        ttl: Time to live in seconds
    """
    await redis_client.set(key, value, ttl)


async def delete_cached(key: str) -> None:
    """
    Delete key from cache
    
    Args:
        key: Cache key to delete
    """
    await redis_client.delete(key)


async def invalidate_repo_cache(repo_id: UUID) -> None:
    """
    Invalidate all cache entries for a repository
    
    Args:
        repo_id: Repository ID
    """
    patterns = [
        f"health:{repo_id}*",
        f"risks:{repo_id}*",
        f"impact:{repo_id}*",
    ]
    
    for pattern in patterns:
        await redis_client.invalidate_pattern(pattern)


async def invalidate_user_cache(user_id: UUID) -> None:
    """
    Invalidate all cache entries for a user
    
    Args:
        user_id: User ID
    """
    pattern = f"repos:user:{user_id}"
    await redis_client.invalidate_pattern(pattern)


async def cache_health_score(repo_id: UUID, data: dict) -> None:
    """
    Cache health score data
    
    Args:
        repo_id: Repository ID
        data: Health score data
    """
    key = CacheKeys.health_score(repo_id)
    await set_cached(key, data, CacheTTL.HEALTH_SCORE)


async def cache_risk_predictions(repo_id: UUID, data: dict) -> None:
    """
    Cache risk predictions data
    
    Args:
        repo_id: Repository ID
        data: Risk predictions data
    """
    key = CacheKeys.risk_predictions(repo_id)
    await set_cached(key, data, CacheTTL.RISK_PREDICTIONS)


async def cache_business_impact(repo_id: UUID, data: dict) -> None:
    """
    Cache business impact data
    
    Args:
        repo_id: Repository ID
        data: Business impact data
    """
    key = CacheKeys.business_impact(repo_id)
    await set_cached(key, data, CacheTTL.BUSINESS_IMPACT)


async def cache_job_status(job_id: str, data: dict) -> None:
    """
    Cache job status data
    
    Args:
        job_id: Job ID
        data: Job status data
    """
    key = CacheKeys.job_status(job_id)
    await set_cached(key, data, CacheTTL.JOB_STATUS)
