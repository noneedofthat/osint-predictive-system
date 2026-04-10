from sqlalchemy import Column, String, Text, Integer, TIMESTAMP, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid

from app.db.session import Base


class BackgroundJob(Base):
    __tablename__ = "background_jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(String(255), nullable=False, unique=True)
    task_name = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False)  # 'queued', 'running', 'completed', 'failed'
    progress = Column(Integer, server_default="0")
    result = Column(JSONB, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
