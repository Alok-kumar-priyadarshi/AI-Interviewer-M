"""Tests of the User service. Every test is undone at the end, so real data never changes."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

import other_services
from config import Settings
from database import engine, get_session
from main import app
from models import Base, LoginSession, User

pytestmark = pytest.mark.anyio

ASHA = {"email": "asha@example.com", "password": "a good password", "name": "Asha", "accept_privacy": True}


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def db():
    async with engine.connect() as connection:
        # Outside the tests, every statement is saved at once. Here, nothing may be saved.
        await connection.execution_options(isolation_level="READ COMMITTED")
        transaction = await connection.begin()
        await connection.run_sync(Base.metadata.create_all)
        async with AsyncSession(
            connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as session:
            yield session
        await transaction.rollback()
    await engine.dispose()


@pytest.fixture
async def client(db):
    app.dependency_overrides[get_session] = lambda: db
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app, client=("test-ip", 1)), base_url="https://test"
    ) as client:
        yield client
    app.dependency_overrides.clear()


async def register(client, **changes):
    return await client.post("/api/users/register", json=ASHA | changes)


async def login(client, password=ASHA["password"], email=ASHA["email"]):
    return await client.post("/api/users/login", json={"email": email, "password": password})


def token_of(response):
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def delete_account(client, headers, password=ASHA["password"]):
    return await client.request("DELETE", "/api/users/me", json={"password": password}, headers=headers)


async def test_register_login_refresh_and_logout(client):
    reply = await register(client, email="Asha@Example.com")
    assert reply.status_code == 201
    cookie = reply.headers["set-cookie"].lower()
    assert all(part in cookie for part in ("httponly", "secure", "samesite=strict", "path=/api/users"))

    me = await client.get("/api/users/me", headers=token_of(reply))
    assert me.json() == {"email": "asha@example.com", "name": "Asha"}

    assert (await login(client)).status_code == 200
    assert (await client.post("/api/users/refresh")).json()["name"] == "Asha"

    old_cookie = client.cookies["session"]
    assert (await client.post("/api/users/logout")).status_code == 204
    # A copied cookie is useless after logging out.
    client.cookies.set("session", old_cookie)
    assert (await client.post("/api/users/refresh")).status_code == 401


async def test_passwords_and_session_tokens_are_not_saved(client, db):
    await register(client)
    user = await db.scalar(select(User).where(User.email == ASHA["email"]))
    session = await db.scalar(select(LoginSession).where(LoginSession.user_id == user.id))
    assert user.password_hash.startswith("$argon2id$")
    assert session.token_hash != client.cookies["session"]


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "no-email"},
        {"password": "short"},
        {"name": "  "},
        {"name": "a\x00b"},
        {"accept_privacy": False},
    ],
)
async def test_wrong_input_is_refused(client, changes):
    assert (await register(client, **changes)).status_code == 422


async def test_an_email_can_be_used_only_once(client):
    await register(client)
    reply = await register(client, email="ASHA@example.com")
    assert (reply.status_code, reply.json()["detail"]) == (409, "An account with this email already exists.")


async def test_login_does_not_reveal_which_emails_exist(client):
    await register(client)
    wrong_password = await login(client, "wrong password")
    unknown_email = await login(client, email="nobody@example.com")
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


async def test_password_guessing_is_stopped(client):
    await register(client)
    for _ in range(5):
        assert (await login(client, "wrong password")).status_code == 401
    assert (await login(client)).status_code == 429


async def test_right_password_clears_earlier_mistakes(client):
    await register(client)
    for _ in range(2):
        for _ in range(4):
            await login(client, "wrong password")
        assert (await login(client)).status_code == 200


async def test_mass_registration_is_stopped(client):
    replies = [await register(client, email=f"user{number}@example.com") for number in range(6)]
    assert [reply.status_code for reply in replies] == [201] * 5 + [429]


async def test_an_expired_session_does_not_work(client, db):
    await register(client)
    await db.execute(update(LoginSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    assert (await client.post("/api/users/refresh")).status_code == 401


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}])
async def test_account_needs_a_login(client, headers):
    assert (await client.get("/api/users/me", headers=headers)).status_code == 401
    assert (await delete_account(client, headers)).status_code == 401


async def test_delete_account(client, db, monkeypatch):
    asked = []

    async def delete_user_data(user_id):
        asked.append(user_id)
        return True

    monkeypatch.setattr(other_services, "delete_user_data", delete_user_data)
    headers = token_of(await register(client))
    assert (await delete_account(client, headers, "wrong password")).status_code == 403
    assert not asked

    assert (await delete_account(client, headers)).status_code == 204
    assert len(asked) == 1
    assert (await client.get("/api/users/me", headers=headers)).status_code == 401
    assert (await register(client)).status_code == 201


async def test_account_stays_if_another_service_fails(client, monkeypatch):
    async def delete_user_data(user_id):
        return False

    monkeypatch.setattr(other_services, "delete_user_data", delete_user_data)
    headers = token_of(await register(client))
    assert (await delete_account(client, headers)).status_code == 503
    assert (await login(client)).status_code == 200


def test_a_slash_at_the_end_of_an_address_is_removed():
    names = ("resume_url", "interview_url", "evaluation_url", "speech_url")
    changed = Settings(**dict.fromkeys(names, "https://a.test/"))
    assert {getattr(changed, name) for name in names} == {"https://a.test"}


async def test_failed_calls_to_other_services_are_noticed(monkeypatch):
    def answer(request):
        assert request.headers["X-Service-Key"]
        return httpx.Response(500 if request.url.port == 8003 else 204)

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **options: real_client(transport=httpx.MockTransport(answer), **options)
    )
    assert await other_services.delete_user_data("some-id") is False
