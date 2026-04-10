from sqlalchemy import Column, String, Text, TIMESTAMP, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class Report(Base):
    __tablename__ = "reports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    report_type = Column(String(50), nullable=False)  # 'ceo' or 'technical'
    pdf_path = Column(Text, nullable=True)
    json_path = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    generated_at = Column(TIMESTAMP, server_default=func.now())
    generated_by = Column(UUID(as_uuid=True), nullable=True)
    
    # Relationships
    repository = relationship("Repository", back_populates="reports")
