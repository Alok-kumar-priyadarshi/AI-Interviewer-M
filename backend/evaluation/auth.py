"""Checks who is calling: a logged-in user, or another service."""

import secrets
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import settings

_bearer = HTTPBearer(auto_error=False)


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


def require_service_key(x_service_key: Annotated[str, Header()] = "") -> None:
    if not secrets.compare_digest(x_service_key.encode(), settings.service_key.encode()):
        raise HTTPException(401, "Only for other services.")


UserId = Annotated[UUID, Depends(get_user_id)]
