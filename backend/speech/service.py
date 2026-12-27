"""What each route does."""

from collections import Counter
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from anyio import CapacityLimiter, to_thread
from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

import ai
import voice
from models import Transcription

MAX_SIZE = 4 * 1024 * 1024
MAX_PER_MINUTE = 6
MAX_WAITING = 25  # Texts that one user can have in the queue

_one_at_a_time = CapacityLimiter(1)  # The voice model already uses the whole processor
_waiting: Counter[UUID] = Counter()


async def transcribe(db: AsyncSession, user_id: UUID, audio: bytes) -> str:
    file_name = _get_file_name(audio)
    now = datetime.now(UTC)
    used = select(func.count(Transcription.id)).where(
        Transcription.user_id == user_id, Transcription.created_at > now - timedelta(minutes=1)
    )
    if await db.scalar(used) >= MAX_PER_MINUTE:
        raise HTTPException(429, "Too many recordings. Please wait a minute.")
    # Saved first, so failed attempts count too.
    transcription = Transcription(user_id=user_id, created_at=now)
    db.add(transcription)
    await db.commit()

    text, seconds = await ai.transcribe(audio, file_name)
    transcription.seconds = Decimal(str(seconds)) if seconds is not None else None
    await db.commit()
    return text


async def read_aloud(user_id: UUID, text: str) -> bytes:
    if _waiting[user_id] >= MAX_WAITING:
        raise HTTPException(429, "Too many texts to read. Please wait a moment.")
    _waiting[user_id] += 1
    try:
        return await to_thread.run_sync(voice.create_audio, text, limiter=_one_at_a_time)
    finally:
        _waiting[user_id] -= 1
        if not _waiting[user_id]:
            del _waiting[user_id]


async def delete_user_data(db: AsyncSession, user_id: UUID) -> None:
    await db.execute(delete(Transcription).where(Transcription.user_id == user_id))
    await db.commit()


def _get_file_name(audio: bytes) -> str:
    """Groq needs a file name with the right ending. The content decides, not what the browser says."""
    if audio.startswith(b"\x1a\x45\xdf\xa3"):
        return "answer.webm"
    if audio[4:8] == b"ftyp":
        return "answer.mp4"
    if audio.startswith(b"OggS"):
        return "answer.ogg"
    raise HTTPException(415, "This type of recording is not supported.")
