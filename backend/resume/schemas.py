"""Shapes of requests and replies."""

from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from models import Resume


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    summary: str


class Profile(BaseModel):
    """What the AI finds in a resume."""

    model_config = ConfigDict(extra="forbid")

    role: str
    field: Literal["tech", "non_tech"]
    skills: list[str]
    projects: list[Project]


class ResumeReply(BaseModel):
    id: UUID
    file_name: str
    status: str
    role: str | None
    has_file: bool
    created_at: datetime

    @classmethod
    def of(cls, resume: Resume) -> Self:
        return cls(
            id=resume.id,
            file_name=resume.file_name,
            status=resume.status,
            role=resume.profile["role"] if resume.profile else None,
            has_file=resume.has_file,
            created_at=resume.created_at,
        )


class SearchRequest(BaseModel):
    user_id: UUID
    skills: list[str] = Field(max_length=10)


class ResumePart(BaseModel):
    skill: str
    text: str


class SearchReply(BaseModel):
    parts: list[ResumePart]
