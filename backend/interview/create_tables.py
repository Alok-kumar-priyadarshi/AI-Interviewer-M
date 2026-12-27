"""Creates the tables of this service. Safe to run again: existing tables are not changed."""

import asyncio

from database import engine
from models import Base


async def create_tables() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    await engine.dispose()
    print("Tables are ready:", ", ".join(Base.metadata.tables))


if __name__ == "__main__":
    asyncio.run(create_tables())
