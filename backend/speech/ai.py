"""Asks Groq to turn a recording into text."""

import logging

from fastapi import HTTPException
from groq import APIError, AsyncGroq, BadRequestError

from config import settings

MODELS = ["whisper-large-v3-turbo", "whisper-large-v3"]  # The second is used if the first fails

logger = logging.getLogger(__name__)
_client = AsyncGroq(api_key=settings.groq_api_key, timeout=60, max_retries=1)


async def transcribe(audio: bytes, file_name: str) -> tuple[str, float | None]:
    """Returns the text and the length in seconds. The recording stays in memory only."""
    for model in MODELS:
        try:
            result = await _client.audio.transcriptions.create(
                model=model,
                file=(file_name, audio),
                language="en",
                response_format="verbose_json",
                temperature=0,
            )
        except BadRequestError as error:
            # The recording itself is the problem, so another model cannot help.
            logger.warning("%s refused a recording", model)
            raise HTTPException(422, "The recording cannot be read. Please record again.") from error
        except APIError as error:
            logger.warning("%s failed: %s", model, type(error).__name__)
        else:
            return result.text.strip(), getattr(result, "duration", None)
    raise HTTPException(503, "Voice does not work right now. Please try again, or type your answer.")
