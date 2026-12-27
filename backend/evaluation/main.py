"""Evaluation service: scores, results and progress."""

from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI

import service
from auth import UserId, require_service_key
from database import Db, open_connections
from schemas import ProgressPoint, ResultReply, ScoringReply

app = FastAPI(title="Evaluation service", lifespan=open_connections)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/evaluations/progress")
async def progress(level: Literal["easy", "medium", "hard"], user_id: UserId, db: Db) -> list[ProgressPoint]:
    return await service.get_progress(db, user_id, level)


@app.post("/api/evaluations/{interview_id}/score")
async def score(interview_id: UUID, user_id: UserId, db: Db) -> ScoringReply:
    return await service.score_next(db, user_id, interview_id)


@app.get("/api/evaluations/{interview_id}")
async def result(interview_id: UUID, user_id: UserId, db: Db) -> ResultReply:
    return await service.get_result(db, user_id, interview_id)


# Only for other services


@app.delete(
    "/internal/evaluations/{interview_id}", status_code=204, dependencies=[Depends(require_service_key)]
)
async def delete_result(interview_id: UUID, user_id: UUID, db: Db) -> None:
    await service.delete_result(db, user_id, interview_id)


@app.delete("/internal/users/{user_id}", status_code=204, dependencies=[Depends(require_service_key)])
async def delete_user_data(user_id: UUID, db: Db) -> None:
    await service.delete_user_data(db, user_id)
