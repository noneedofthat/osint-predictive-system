from sqlalchemy import Column, String, Integer, TIMESTAMP, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class DeploymentEvent(Base):
    __tablename__ = "deployment_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    environment = Column(String(50), nullable=False)
    status = Column(String(50), nullable=False)  # 'success', 'failed', 'rolled_back'
    duration_minutes = Column(Integer, nullable=True)
    deployed_at = Column(TIMESTAMP, nullable=False)
    deployed_by = Column(String(255), nullable=True)
    
    # Relationships
    repository = relationship("Repository", back_populates="deployment_events")
