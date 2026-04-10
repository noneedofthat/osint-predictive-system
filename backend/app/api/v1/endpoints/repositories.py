from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List
import logging

from app.core.auth import get_current_user
from app.core.security import encrypt_token
from app.db.session import get_db
from app.db.redis_client import redis_client
from app.models.repository import Repository
from app.schemas.repository import (
    RepositoryConnectRequest,
    RepositoryResponse,
    RepositoryListResponse
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/connect", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def connect_repository(
    request: RepositoryConnectRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Connect a new GitHub or GitLab repository
    
    - **provider**: github or gitlab
    - **repo_url**: Full repository URL
    - **access_token**: Personal access token for the repository
    """
    try:
        # Extract repository name from URL
        repo_name = request.repo_url.rstrip('/').split('/')[-1]
        
        # Check if repository already exists for this user
        existing_repo = db.query(Repository).filter(
            Repository.repo_url == request.repo_url,
            Repository.owner_id == current_user["id"]
        ).first()
        
        if existing_repo:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Repository already connected"
            )
        
        # Encrypt access token before storing
        encrypted_token = encrypt_token(request.access_token)
        
        # Create new repository record
        new_repo = Repository(
            name=repo_name,
            provider=request.provider,
            repo_url=request.repo_url,
            access_token_encrypted=encrypted_token,
            owner_id=UUID(current_user["id"])
        )
        
        db.add(new_repo)
        db.commit()
        db.refresh(new_repo)
        
        # Invalidate user's repository list cache
        await redis_client.delete(f"repos:user:{current_user['id']}")
        
        logger.info(f"Repository connected: {repo_name} by user {current_user['id']}")
        
        return new_repo
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error connecting repository: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to connect repository"
        )


@router.get("", response_model=RepositoryListResponse)
async def list_repositories(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all repositories for the current user
    """
    try:
        # Try to get from cache
        cache_key = f"repos:user:{current_user['id']}"
        cached_data = await redis_client.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Query from database
        repositories = db.query(Repository).filter(
            Repository.owner_id == current_user["id"]
        ).order_by(Repository.created_at.desc()).all()
        
        response = RepositoryListResponse(
            repositories=[RepositoryResponse.from_orm(repo) for repo in repositories],
            total=len(repositories)
        )
        
        # Cache the result
        await redis_client.set(cache_key, response.dict(), ttl=60)
        
        return response
        
    except Exception as e:
        logger.error(f"Error listing repositories: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve repositories"
        )


@router.get("/{repo_id}", response_model=RepositoryResponse)
async def get_repository(
    repo_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get details of a specific repository
    """
    try:
        repository = db.query(Repository).filter(
            Repository.id == repo_id,
            Repository.owner_id == current_user["id"]
        ).first()
        
        if not repository:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository not found"
            )
        
        return repository
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving repository: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve repository"
        )


@router.delete("/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository(
    repo_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Remove a repository connection
    
    This will also delete all associated data (commits, metrics, predictions, etc.)
    due to CASCADE delete constraints.
    """
    try:
        repository = db.query(Repository).filter(
            Repository.id == repo_id,
            Repository.owner_id == current_user["id"]
        ).first()
        
        if not repository:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository not found"
            )
        
        db.delete(repository)
        db.commit()
        
        # Invalidate caches
        await redis_client.delete(f"repos:user:{current_user['id']}")
        await redis_client.invalidate_pattern(f"*:{repo_id}:*")
        
        logger.info(f"Repository deleted: {repo_id} by user {current_user['id']}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting repository: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete repository"
        )
