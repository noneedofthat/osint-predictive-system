from sqlalchemy import Column, String, Text, Float, TIMESTAMP, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class Repository(Base):
    __tablename__ = "repositories"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    provider = Column(String(50), nullable=False)  # 'github' or 'gitlab'
    repo_url = Column(Text, nullable=False)
    access_token_encrypted = Column(Text, nullable=False)
    owner_id = Column(UUID(as_uuid=True), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    last_analyzed_at = Column(TIMESTAMP, nullable=True)
    health_score = Column(Float, nullable=True)
    
    # Relationships
    commits = relationship("Commit", back_populates="repository", cascade="all, delete-orphan")
    file_metrics = relationship("FileMetric", back_populates="repository", cascade="all, delete-orphan")
    health_scores = relationship("HealthScore", back_populates="repository", cascade="all, delete-orphan")
    risk_predictions = relationship("RiskPrediction", back_populates="repository", cascade="all, delete-orphan")
    test_coverage = relationship("TestCoverage", back_populates="repository", cascade="all, delete-orphan")
    deployment_events = relationship("DeploymentEvent", back_populates="repository", cascade="all, delete-orphan")
    business_impact = relationship("BusinessImpact", back_populates="repository", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="repository", cascade="all, delete-orphan")
    business_config = relationship("BusinessConfig", back_populates="repository", uselist=False, cascade="all, delete-orphan")
