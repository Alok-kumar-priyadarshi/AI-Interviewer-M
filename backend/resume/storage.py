"""Keeps the original resume files in a private bucket of Neon Object Storage."""

import asyncio
from functools import lru_cache
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from config import settings


class StorageError(Exception):
    """The storage did not do what we asked."""


def is_connected() -> bool:
    return bool(
        settings.aws_endpoint_url_s3
        and settings.aws_region
        and settings.aws_access_key_id
        and settings.aws_secret_access_key
    )


async def upload(name: str, file_type: str, data: bytes) -> None:
    await _send("put_object", Key=name, Body=data, ContentType=file_type)


async def download(name: str) -> bytes:
    return await _send("get_object", Key=name)


async def delete(name: str) -> None:
    """Also succeeds if the file is already gone."""
    await _send("delete_object", Key=name)


async def _send(action: str, **options: Any) -> bytes:
    """Returns the content of the reply. boto3 has no async version, so it runs in a thread."""

    def call() -> bytes:
        reply = getattr(_connect(), action)(Bucket=settings.storage_bucket, **options)
        return reply["Body"].read() if "Body" in reply else b""

    if not is_connected():
        raise StorageError("The AWS_... settings are empty")
    try:
        return await asyncio.to_thread(call)
    except (BotoCoreError, ClientError) as error:
        raise StorageError(f"{action} failed: {error}") from error


@lru_cache
def _connect() -> Any:
    return boto3.client(
        "s3",
        endpoint_url=settings.aws_endpoint_url_s3,
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        config=Config(
            s3={"addressing_style": "path"},  # Neon knows no other style
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
            connect_timeout=10,
            read_timeout=30,
            retries={"total_max_attempts": 2},
        ),
    )
