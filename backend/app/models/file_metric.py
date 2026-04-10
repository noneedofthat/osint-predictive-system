from sqlalchemy import Column, Text, Integer, TIMESTAMP, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class FileMetric(Base):
    __tablename__ = "file_metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(Text, nullable=False)
    complexity = Column(Integer, nullable=False)
    churn = Column(Integer, nullable=False)
    lines_of_code = Column(Integer, nullable=False)
    last_modified = Column(TIMESTAMP, nullable=False)
    primary_author = Column(Text, nullable=True)
    unique_authors = Column(Integer, nullable=True)
    change_frequency = Column(Integer, nullable=True)
    analyzed_at = Column(TIMESTAMP, server_default=func.now())
    
    # Relationships
    repository = relationship("Repository", back_populates="file_metrics")
