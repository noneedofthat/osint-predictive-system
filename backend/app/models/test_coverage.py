from sqlalchemy import Column, Text, Integer, Float, TIMESTAMP, ForeignKey, func, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class TestCoverage(Base):
    __tablename__ = "test_coverage"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(Text, nullable=False)
    coverage_percentage = Column(Float, nullable=False)
    lines_covered = Column(Integer, nullable=True)
    lines_total = Column(Integer, nullable=True)
    measured_at = Column(TIMESTAMP, server_default=func.now())
    
    __table_args__ = (
        CheckConstraint('coverage_percentage >= 0 AND coverage_percentage <= 100', name='ck_coverage_range'),
    )
    
    # Relationships
    repository = relationship("Repository", back_populates="test_coverage")
