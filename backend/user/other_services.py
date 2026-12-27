"""Calls to the other services."""

import asyncio
import logging
from uuid import UUID

import httpx

from config import settings

logger = logging.getLogger(__name__)


async def delete_user_data(user_id: UUID) -> bool:
    """Ask every service to delete the user's data. Returns False if one of them failed."""
    addresses = (settings.resume_url, settings.interview_url, settings.evaluation_url, settings.speech_url)
    async with httpx.AsyncClient(timeout=30, headers={"X-Service-Key": settings.service_key}) as client:
        results = await asyncio.gather(
            *(client.delete(f"{address}/internal/users/{user_id}") for address in addresses),
            return_exceptions=True,
        )
    failed = [
        address
        for address, result in zip(addresses, results, strict=True)
        if isinstance(result, BaseException) or not result.is_success
    ]
    if failed:
        logger.error("User data could not be deleted in: %s", ", ".join(failed))
    return not failed
