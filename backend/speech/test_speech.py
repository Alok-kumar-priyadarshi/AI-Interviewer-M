"""Tests of the Speech service. Every test is undone at the end, so real data never changes.

Groq and the voice model are replaced by simple stand-ins.
"""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx
import jwt
import pytest
from groq import APIConnectionError, BadRequestError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

import ai
import service
import voice
from config import settings
from database import engine, get_session
from main import app
from models import Base, Transcription

pytestmark = pytest.mark.anyio

SERVICE_KEY = {"X-Service-Key": settings.service_key}
WEBM = b"\x1a\x45\xdf\xa3 a recording"
REQUEST = httpx.Request("POST", "https://groq.test")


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
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="https://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def groq(monkeypatch):
    """`replies` can hold a text or an error for each next request."""
    state = SimpleNamespace(replies=[], asked=[])

    async def create(**request):
        state.asked.append((request["model"], request["file"][0]))
        reply = state.replies.pop(0) if state.replies else " Hello. "
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(text=reply, duration=2.5)

    monkeypatch.setattr(ai._client.audio.transcriptions, "create", create)
    return state


def new_user():
    claims = {"sub": str(uuid4()), "exp": datetime.now(UTC) + timedelta(minutes=5)}
    return {"Authorization": f"Bearer {jwt.encode(claims, settings.jwt_secret, 'HS256')}"}


def id_of(user):
    return jwt.decode(user["Authorization"][7:], settings.jwt_secret, ["HS256"])["sub"]


async def send(client, user, audio=WEBM):
    return await client.post("/api/speech", content=audio, headers=user)


async def test_a_recording_becomes_text(client, db, groq):
    user = new_user()
    assert (await send(client, user)).json() == {"text": "Hello."}
    assert groq.asked == [("whisper-large-v3-turbo", "answer.webm")]
    seconds = select(Transcription.seconds).where(Transcription.user_id == id_of(user))
    assert float(await db.scalar(seconds)) == 2.5


@pytest.mark.parametrize(
    ("audio", "status"),
    [(b"", 415), (b"just text", 415), (WEBM + b"0" * service.MAX_SIZE, 413)],
    ids=["empty", "text", "too large"],
)
async def test_wrong_recordings_are_refused(client, groq, audio, status):
    assert (await send(client, new_user(), audio)).status_code == status
    assert not groq.asked


async def test_safari_recordings_work(client, groq):
    assert (await send(client, new_user(), b"\x00\x00\x00\x20ftypmp42")).status_code == 200
    assert groq.asked[0][1] == "answer.mp4"


async def test_second_model_is_used_if_the_first_fails(client, groq):
    problem = APIConnectionError(request=REQUEST)
    groq.replies = [problem, "Second"]
    assert (await send(client, new_user())).json() == {"text": "Second"}
    groq.replies = [problem, problem]
    assert (await send(client, new_user())).status_code == 503


async def test_a_damaged_recording_is_refused(client, groq):
    groq.replies = [BadRequestError("bad file", response=httpx.Response(400, request=REQUEST), body=None)]
    assert (await send(client, new_user())).status_code == 422
    assert len(groq.asked) == 1


async def test_recordings_are_limited(client):
    user = new_user()
    assert [(await send(client, user)).status_code for _ in range(7)] == [200] * 6 + [429]
    assert (await send(client, new_user())).status_code == 200


async def test_a_text_is_read_aloud(client, monkeypatch):
    monkeypatch.setattr(voice, "create_audio", lambda text: b"audio of " + text.encode())
    user = new_user()
    reply = await client.post("/api/speech/voice", json={"text": " Hello. "}, headers=user)
    assert (reply.content, reply.headers["content-type"]) == (b"audio of Hello.", "audio/mpeg")
    for text in ("", " ...", "a" * 801):
        reply = await client.post("/api/speech/voice", json={"text": text}, headers=user)
        assert reply.status_code == 422
    assert not service._waiting


async def test_texts_in_the_queue_are_limited(client, monkeypatch):
    monkeypatch.setitem(service._waiting, UUID(id_of(user := new_user())), service.MAX_WAITING)
    assert (await client.post("/api/speech/voice", json={"text": "Hi"}, headers=user)).status_code == 429


async def test_login_is_needed(client):
    assert (await send(client, {})).status_code == 401
    assert (await client.post("/api/speech/voice", json={"text": "Hi"})).status_code == 401
    assert (await client.delete(f"/internal/users/{uuid4()}")).status_code == 401


async def test_deleting_a_user_removes_only_their_data(client, db):
    user, other = new_user(), new_user()
    await send(client, user)
    await send(client, other)
    assert (await client.delete(f"/internal/users/{id_of(user)}", headers=SERVICE_KEY)).status_code == 204

    async def count(owner):
        query = select(func.count(Transcription.id)).where(Transcription.user_id == id_of(owner))
        return await db.scalar(query)

    assert (await count(user), await count(other)) == (0, 1)
