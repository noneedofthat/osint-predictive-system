from sqlalchemy import Column, Float, TIMESTAMP, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class BusinessConfig(Base):
    __tablename__ = "business_config"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, unique=True)
    revenue_per_hour = Column(Float, nullable=False)
    dev_cost_per_hour = Column(Float, nullable=False)
    opportunity_cost_per_day = Column(Float, nullable=False)
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # Relationships
    repository = relationship("Repository", back_populates="business_config")
