from sqlalchemy import Column, String, Text, Float, TIMESTAMP, ForeignKey, func, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class RiskPrediction(Base):
    __tablename__ = "risk_predictions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    component_name = Column(String(255), nullable=False)
    risk_score = Column(Float, nullable=False)
    failure_likelihood = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    explanation = Column(Text, nullable=False)
    contributing_factors = Column(JSONB, nullable=True)
    data_sources = Column(JSONB, nullable=True)
    predicted_at = Column(TIMESTAMP, server_default=func.now())
    
    __table_args__ = (
        CheckConstraint('risk_score >= 0 AND risk_score <= 100', name='ck_risk_score_range'),
    )
    
    # Relationships
    repository = relationship("Repository", back_populates="risk_predictions")
