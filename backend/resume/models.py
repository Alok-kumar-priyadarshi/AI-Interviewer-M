"""Database tables."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import DDL, DateTime, ForeignKey, Index, event, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True), dict[str, Any]: JSONB}


# PostgreSQL needs this extension for the embeddings.
event.listen(Base.metadata, "before_create", DDL("CREATE EXTENSION IF NOT EXISTS vector"))


class Resume(Base):
    __tablename__ = "resumes"
    __table_args__ = (Index("resumes_user", "user_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID]
    file_name: Mapped[str]
    file_type: Mapped[str]
    has_file: Mapped[bool]  # The original is in the storage, with the ID of the resume as its name
    content: Mapped[str]  # Text of the resume, without contact details
    profile: Mapped[dict[str, Any] | None]  # Role, field, skills and projects
    status: Mapped[str]  # uploaded, ready or rejected
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ResumeChunk(Base):
    """One part of a resume, with its meaning as numbers. Used to find the parts that fit a skill."""

    __tablename__ = "resume_chunks"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    resume_id: Mapped[UUID] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    content: Mapped[str]
    embedding: Mapped[Any] = mapped_column(Vector(384))
