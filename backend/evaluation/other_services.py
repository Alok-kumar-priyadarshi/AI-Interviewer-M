"""Calls to the Interview service."""

import logging
from uuid import UUID

import httpx
from fastapi import HTTPException

from config import settings
from schemas import FinishedInterview

logger = logging.getLogger(__name__)


async def get_answers(user_id: UUID, interview_id: UUID) -> FinishedInterview:
    url = f"{settings.interview_url}/internal/interviews/{interview_id}/answers"
    try:
        async with httpx.AsyncClient(timeout=30, headers={"X-Service-Key": settings.service_key}) as client:
            response = await client.get(url, params={"user_id": str(user_id)})
    except httpx.HTTPError as error:
        logger.exception("GET %s failed", url)
        raise HTTPException(503, "The answers cannot be reached. Please try again.") from error
    if response.status_code in (404, 409):
        # Meant for the user, such as "This interview is not finished yet."
        raise HTTPException(response.status_code, response.json()["detail"])
    if not response.is_success:
        logger.error("GET %s returned %s", url, response.status_code)
        raise HTTPException(503, "The answers cannot be read right now. Please try again.")
    return FinishedInterview.model_validate_json(response.content)
