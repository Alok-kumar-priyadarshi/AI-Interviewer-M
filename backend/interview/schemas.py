"""Shapes of requests and replies."""

from datetime import datetime
from typing import Annotated, Any, Literal, Self
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from models import Interview, Question


class StartRequest(BaseModel):
    resume_id: UUID
    level: Literal["easy", "medium", "hard"]


class AnswerRequest(BaseModel):
    question_id: UUID
    # Empty means skipped. PostgreSQL cannot store the character \x00.
    answer: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=5000, pattern=r"^[^\x00]*$")
    ] = ""


class QuestionReply(BaseModel):
    id: UUID
    position: int
    kind: str
    text: str

    @classmethod
    def of(cls, question: Question) -> Self:
        return cls(id=question.id, position=question.position, kind=question.kind, text=question.question)


class InterviewReply(BaseModel):
    id: UUID
    level: str
    status: str
    total: int  # Main questions. Follow-ups are extra
    question: QuestionReply | None
    # Lets the browser show it at once, and prepare its voice. A follow-up can still come first
    next_question: QuestionReply | None

    @classmethod
    def of(cls, interview: Interview, total: int, waiting: list[Question]) -> Self:
        current, following, *_ = [*map(QuestionReply.of, waiting[:2]), None, None]
        return cls(
            id=interview.id,
            level=interview.level,
            status=interview.status,
            total=total,
            question=current,
            next_question=following,
        )


class InterviewSummary(BaseModel):
    id: UUID
    role: str
    level: str
    status: str
    created_at: datetime


class FinishedAnswer(BaseModel):
    question_id: UUID
    skill: str
    question: str
    key_points: list[dict[str, Any]]
    sample_answer: str
    answer: str | None


class FinishedInterview(BaseModel):
    """What the Evaluation service needs to score an interview."""

    level: str
    ended_early: bool
    answers: list[FinishedAnswer]
