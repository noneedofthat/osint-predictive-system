from sqlalchemy import Column, String, Float, TIMESTAMP, ForeignKey, func, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class HealthScore(Base):
    __tablename__ = "health_scores"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    component_name = Column(String(255), nullable=False)
    score = Column(Float, nullable=False)
    complexity_score = Column(Float, nullable=True)
    churn_score = Column(Float, nullable=True)
    test_coverage_score = Column(Float, nullable=True)
    ownership_score = Column(Float, nullable=True)
    deployment_stability_score = Column(Float, nullable=True)
    calculated_at = Column(TIMESTAMP, server_default=func.now())
    
    __table_args__ = (
        CheckConstraint('score >= 0 AND score <= 100', name='ck_health_score_range'),
    )
    
    # Relationships
    repository = relationship("Repository", back_populates="health_scores")
