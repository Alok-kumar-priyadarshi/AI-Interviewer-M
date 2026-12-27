"""Database tables."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True), list[dict[str, Any]]: JSONB}


class Evaluation(Base):
    """The result of one interview."""

    __tablename__ = "evaluations"
    __table_args__ = (Index("evaluations_user", "user_id", "level", "created_at"),)

    interview_id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID]
    level: Mapped[str]
    counts_for_progress: Mapped[bool]  # False if the interview was ended early
    overall_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2)
    )  # 0 to 100. Empty until all is scored
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class AnswerScore(Base):
    """A copy of one question and its answer, with the score."""

    __tablename__ = "answer_scores"
    __table_args__ = (Index("answer_scores_interview", "interview_id", "number"),)

    question_id: Mapped[UUID] = mapped_column(primary_key=True)
    interview_id: Mapped[UUID] = mapped_column(ForeignKey("evaluations.interview_id", ondelete="CASCADE"))
    number: Mapped[int]  # Order on the result page
    skill: Mapped[str]
    question: Mapped[str]
    key_points: Mapped[list[dict[str, Any]]]
    sample_answer: Mapped[str]
    answer: Mapped[str | None]  # Empty means skipped
    marks: Mapped[list[dict[str, Any]] | None]  # What the AI found for each key point
    score: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))  # 0 to 10. Empty until scored
