from pydantic import BaseModel, Field, HttpUrl, validator
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID


class RepositoryConnectRequest(BaseModel):
    """Request model for connecting a repository"""
    provider: Literal["github", "gitlab"] = Field(..., description="Git provider")
    repo_url: str = Field(..., description="Repository URL")
    access_token: str = Field(..., description="Access token for repository")
    
    @validator('repo_url')
    def validate_repo_url(cls, v):
        """Validate repository URL format"""
        if not v.startswith(('https://github.com/', 'https://gitlab.com/')):
            raise ValueError('Repository URL must be from GitHub or GitLab')
        return v


class RepositoryResponse(BaseModel):
    """Response model for repository"""
    id: UUID
    name: str
    provider: str
    repo_url: str
    owner_id: UUID
    created_at: datetime
    last_analyzed_at: Optional[datetime] = None
    health_score: Optional[float] = None
    
    class Config:
        from_attributes = True


class RepositoryListResponse(BaseModel):
    """Response model for repository list"""
    repositories: list[RepositoryResponse]
    total: int
