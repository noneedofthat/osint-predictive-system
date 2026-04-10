from sqlalchemy import Column, String, Text, Integer, TIMESTAMP, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.db.session import Base


class Commit(Base):
    __tablename__ = "commits"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repo_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    commit_hash = Column(String(40), nullable=False)
    author_name = Column(String(255), nullable=True)
    author_email = Column(String(255), nullable=True)
    commit_date = Column(TIMESTAMP, nullable=False)
    message = Column(Text, nullable=True)
    files_changed = Column(Integer, nullable=True)
    insertions = Column(Integer, nullable=True)
    deletions = Column(Integer, nullable=True)
    
    # Relationships
    repository = relationship("Repository", back_populates="commits")
