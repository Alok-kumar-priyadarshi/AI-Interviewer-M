"""Database tables."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True), list[dict[str, Any]]: JSONB}


class Interview(Base):
    __tablename__ = "interviews"
    __table_args__ = (
        Index("interviews_user", "user_id", "created_at"),
        # The database itself refuses a second unfinished interview, even if two requests arrive together.
        Index(
            "one_unfinished_interview",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'in_progress'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID]
    resume_id: Mapped[UUID]
    role: Mapped[str]  # Copied from the resume, so it stays if the resume is deleted
    level: Mapped[str]  # easy, medium or hard
    status: Mapped[str] = mapped_column(default="in_progress")  # in_progress, completed or ended_early
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    finished_at: Mapped[datetime | None]


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (UniqueConstraint("interview_id", "position", "kind"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    interview_id: Mapped[UUID] = mapped_column(ForeignKey("interviews.id", ondelete="CASCADE"))
    position: Mapped[int]  # A follow-up has the same position as its main question
    kind: Mapped[str]  # general, resume or follow_up
    skill: Mapped[str]
    question: Mapped[str]
    key_points: Mapped[list[dict[str, Any]]]  # What a good answer contains, with a weight from 1 to 3
    sample_answer: Mapped[str]
    answer: Mapped[str | None]
    finished_at: Mapped[datetime | None]  # Finished without an answer means skipped
