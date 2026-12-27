"""Shapes of requests and replies."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class FinishedAnswer(BaseModel):
    question_id: UUID
    skill: str
    question: str
    key_points: list[dict[str, Any]]
    sample_answer: str
    answer: str | None


class FinishedInterview(BaseModel):
    """What the Interview service sends."""

    level: str
    ended_early: bool
    answers: list[FinishedAnswer]


class ScoringReply(BaseModel):
    scored: int
    total: int


class AnswerReply(BaseModel):
    number: int
    skill: str
    question: str
    answer: str | None
    score: float
    missed_points: list[str]
    sample_answer: str


class ResultReply(BaseModel):
    level: str
    overall_score: float
    strengths: list[str]
    weak_areas: list[str]
    answers: list[AnswerReply]


class ProgressPoint(BaseModel):
    interview_id: UUID
    date: datetime
    score: float
