"""Shapes of requests and replies."""

from typing import Annotated

from pydantic import BaseModel, StringConstraints


class VoiceRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=800, pattern=r"[A-Za-z0-9]")]


class TranscriptionReply(BaseModel):
    text: str
