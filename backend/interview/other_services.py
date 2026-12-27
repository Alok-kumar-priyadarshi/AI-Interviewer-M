"""Calls to the Resume and Evaluation services."""

import logging
from typing import Any
from uuid import UUID

import httpx
from fastapi import HTTPException

from config import settings

logger = logging.getLogger(__name__)


async def get_profile(user_id: UUID, resume_id: UUID) -> dict[str, Any]:
    """Role, field, skills and projects."""
    url = f"{settings.resume_url}/internal/resumes/{resume_id}"
    return (await _call("GET", url, params={"user_id": str(user_id)})).json()


async def find_resume_parts(user_id: UUID, resume_id: UUID, skills: list[str]) -> list[str]:
    """The parts of the resume that fit these skills best, without doubles."""
    url = f"{settings.resume_url}/internal/resumes/{resume_id}/search"
    response = await _call("POST", url, json={"user_id": str(user_id), "skills": skills})
    return list(dict.fromkeys(part["text"] for part in response.json()["parts"]))


async def delete_result(user_id: UUID, interview_id: UUID) -> None:
    url = f"{settings.evaluation_url}/internal/evaluations/{interview_id}"
    await _call("DELETE", url, params={"user_id": str(user_id)})


async def _call(method: str, url: str, **options: Any) -> httpx.Response:
    try:
        async with httpx.AsyncClient(timeout=30, headers={"X-Service-Key": settings.service_key}) as client:
            response = await client.request(method, url, **options)
    except httpx.HTTPError as error:
        logger.exception("%s %s failed", method, url)
        raise HTTPException(503, "A part of the app cannot be reached. Please try again.") from error
    if response.status_code in (404, 409):
        # Meant for the user, such as "This resume is not ready yet."
        raise HTTPException(response.status_code, response.json()["detail"])
    if not response.is_success:
        logger.error("%s %s returned %s", method, url, response.status_code)
        raise HTTPException(503, "A part of the app does not work right now. Please try again.")
    return response
