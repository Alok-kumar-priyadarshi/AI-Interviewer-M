"""Passwords and login tokens."""

import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import settings

ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)

_hasher = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
_unknown_user_hash = _hasher.hash(secrets.token_hex())
_bearer = HTTPBearer(auto_error=False)


async def hash_password(password: str) -> str:
    # Hashing is slow on purpose. In a thread, it does not block other requests.
    return await asyncio.to_thread(_hasher.hash, password)


async def password_matches(password: str, password_hash: str | None) -> bool:
    """Takes equally long for an unknown user, so nobody can find out which emails exist."""
    try:
        await asyncio.to_thread(_hasher.verify, password_hash or _unknown_user_hash, password)
    except VerifyMismatchError:
        return False
    return password_hash is not None


def create_access_token(user_id: UUID) -> str:
    expires_at = datetime.now(UTC) + ACCESS_TOKEN_LIFETIME
    return jwt.encode({"sub": str(user_id), "exp": expires_at}, settings.jwt_secret, algorithm="HS256")


def create_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def get_user_id(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> UUID:
    try:
        claims = jwt.decode(
            credentials.credentials if credentials else "",
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
        return UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as error:
        raise HTTPException(401, "Please log in.") from error


UserId = Annotated[UUID, Depends(get_user_id)]
