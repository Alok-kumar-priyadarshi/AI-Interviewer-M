"""User service: accounts and login."""

from typing import Annotated

from fastapi import Cookie, Depends, FastAPI, Request, Response

import service
from auth import UserId, create_access_token
from config import settings
from database import Db, open_connections
from models import User
from schemas import DeleteAccountRequest, LoginReply, LoginRequest, RegisterRequest, UserReply

COOKIE_NAME = "session"
# The browser sends the cookie only to this service, only from our own website, and hides it from scripts.
COOKIE_OPTIONS = {"path": "/api/users", "httponly": True, "secure": True, "samesite": "strict"}

app = FastAPI(title="User service", lifespan=open_connections)


def get_ip(request: Request) -> str:
    if settings.client_ip_header:
        return request.headers.get(settings.client_ip_header, "unknown")
    return request.client.host if request.client else "unknown"


Ip = Annotated[str, Depends(get_ip)]
SessionToken = Annotated[str | None, Cookie(alias=COOKIE_NAME)]


def login_reply(user: User) -> LoginReply:
    return LoginReply(access_token=create_access_token(user.id), name=user.name)


def set_cookie(response: Response, token: str) -> None:
    max_age = int(service.SESSION_LIFETIME.total_seconds())
    response.set_cookie(COOKIE_NAME, token, max_age=max_age, **COOKIE_OPTIONS)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/users/register", status_code=201)
async def register(data: RegisterRequest, response: Response, db: Db, ip: Ip) -> LoginReply:
    user, token = await service.register(db, data, ip)
    set_cookie(response, token)
    return login_reply(user)


@app.post("/api/users/login")
async def login(data: LoginRequest, response: Response, db: Db, ip: Ip) -> LoginReply:
    user, token = await service.login(db, data.email, data.password.get_secret_value(), ip)
    set_cookie(response, token)
    return login_reply(user)


@app.post("/api/users/refresh")
async def refresh(db: Db, session: SessionToken = None) -> LoginReply:
    return login_reply(await service.refresh(db, session))


@app.post("/api/users/logout", status_code=204)
async def logout(response: Response, db: Db, session: SessionToken = None) -> None:
    await service.logout(db, session)
    response.delete_cookie(COOKIE_NAME, **COOKIE_OPTIONS)


@app.get("/api/users/me")
async def show_account(user_id: UserId, db: Db) -> UserReply:
    user = await service.get_user(db, user_id)
    return UserReply(email=user.email, name=user.name)


@app.delete("/api/users/me", status_code=204)
async def delete_account(
    data: DeleteAccountRequest, response: Response, user_id: UserId, db: Db, ip: Ip
) -> None:
    await service.delete_account(db, user_id, data.password.get_secret_value(), ip)
    response.delete_cookie(COOKIE_NAME, **COOKIE_OPTIONS)
