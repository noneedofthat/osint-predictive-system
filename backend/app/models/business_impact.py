from sqlalchemy import Column, Float, TIMESTAMP, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class BusinessImpact(Base):
    __tablename__ = "business_impact"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    total_risk_cost = Column(Float, nullable=False)
    downtime_cost_30d = Column(Float, nullable=True)
    downtime_cost_60d = Column(Float, nullable=True)
    downtime_cost_90d = Column(Float, nullable=True)
    bug_cost_30d = Column(Float, nullable=True)
    bug_cost_60d = Column(Float, nullable=True)
    bug_cost_90d = Column(Float, nullable=True)
    delay_cost_30d = Column(Float, nullable=True)
    delay_cost_60d = Column(Float, nullable=True)
    delay_cost_90d = Column(Float, nullable=True)
    confidence_lower = Column(Float, nullable=True)
    confidence_upper = Column(Float, nullable=True)
    calculated_at = Column(TIMESTAMP, server_default=func.now())
    
    # Relationships
    repository = relationship("Repository", back_populates="business_impact")
