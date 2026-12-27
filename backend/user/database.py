"""Database connection."""

import asyncio
import ssl
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any
from uuid import uuid4

from fastapi import Depends, FastAPI
from sqlalchemy import event, make_url
from sqlalchemy.exc import DisconnectionError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from config import settings

READY_CONNECTIONS = 2
CHECK_AFTER_SECONDS = 60


def _create_engine(address: str) -> AsyncEngine:
    url = make_url(address)
    options: dict[str, Any] = {
        "timeout": 15,
        "command_timeout": 30,
        # Neon's connection pool can switch connections between transactions. Unique names keep
        # prepared statements from getting mixed up.
        "statement_cache_size": 0,
        "prepared_statement_name_func": lambda: f"__asyncpg_{uuid4()}__",
    }
    if url.query.get("sslmode") in ("require", "verify-ca", "verify-full"):
        options["ssl"] = ssl.create_default_context()
    # asyncpg does not know the options in Neon's address, such as sslmode.
    url = url.set(drivername="postgresql+asyncpg", query={})
    return create_async_engine(
        url,
        connect_args=options,
        # Every statement saves itself. Without BEGIN and COMMIT, one statement is one trip to the
        # database instead of four. Changes that belong together must be one statement.
        isolation_level="AUTOCOMMIT",
        pool_recycle=3600,
        hide_parameters=True,
    )


engine = _create_engine(settings.database_url)
new_session = async_sessionmaker(engine, expire_on_commit=False)


@event.listens_for(engine.sync_engine, "connect")
@event.listens_for(engine.sync_engine, "checkin")
def _remember_use(_connection: Any, record: Any) -> None:
    record.info["used_at"] = time.monotonic()


@event.listens_for(engine.sync_engine, "checkout")
def _check_if_unused_for_long(connection: Any, record: Any, _proxy: Any) -> None:
    """Neon can close a connection that is not used. Checking every time would cost a trip."""
    if time.monotonic() - record.info["used_at"] < CHECK_AFTER_SECONDS:
        return
    try:
        engine.dialect.do_ping(connection)
    except Exception as error:
        raise DisconnectionError from error  # The pool then opens a new connection


@asynccontextmanager
async def open_connections(_app: FastAPI) -> AsyncIterator[None]:
    """Connecting takes seconds, so it happens when the service starts and not at the first request."""

    async def connect() -> None:
        async with engine.connect():
            await asyncio.sleep(1)  # Held for a moment, so that the others are really new ones

    task = asyncio.gather(*(connect() for _ in range(READY_CONNECTIONS)), return_exceptions=True)
    yield
    task.cancel()
    await engine.dispose()


async def get_session() -> AsyncIterator[AsyncSession]:
    async with new_session() as session:
        yield session


Db = Annotated[AsyncSession, Depends(get_session)]
