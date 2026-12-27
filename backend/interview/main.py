"""Interview service: questions and answers."""

from uuid import UUID

from fastapi import Depends, FastAPI

import service
from auth import UserId, require_service_key
from database import Db, open_connections
from schemas import AnswerRequest, FinishedInterview, InterviewReply, InterviewSummary, StartRequest

app = FastAPI(title="Interview service", lifespan=open_connections)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/interviews", status_code=201)
async def start(data: StartRequest, user_id: UserId, db: Db) -> InterviewReply:
    return await service.start(db, user_id, data.resume_id, data.level)


@app.get("/api/interviews")
async def list_interviews(user_id: UserId, db: Db) -> list[InterviewSummary]:
    interviews = await service.list_interviews(db, user_id)
    return [InterviewSummary.model_validate(interview, from_attributes=True) for interview in interviews]


@app.get("/api/interviews/{interview_id}")
async def show(interview_id: UUID, user_id: UserId, db: Db) -> InterviewReply:
    return await service.get(db, user_id, interview_id)


@app.post("/api/interviews/{interview_id}/answer")
async def answer(interview_id: UUID, data: AnswerRequest, user_id: UserId, db: Db) -> InterviewReply:
    return await service.answer(db, user_id, interview_id, data.question_id, data.answer)


@app.post("/api/interviews/{interview_id}/finish")
async def finish(interview_id: UUID, user_id: UserId, db: Db) -> InterviewReply:
    return await service.finish(db, user_id, interview_id)


@app.delete("/api/interviews/{interview_id}", status_code=204)
async def delete_interview(interview_id: UUID, user_id: UserId, db: Db) -> None:
    await service.delete_interview(db, user_id, interview_id)


# Only for other services


@app.get("/internal/interviews/{interview_id}/answers", dependencies=[Depends(require_service_key)])
async def show_answers(interview_id: UUID, user_id: UUID, db: Db) -> FinishedInterview:
    return await service.get_answers(db, user_id, interview_id)


@app.delete("/internal/users/{user_id}", status_code=204, dependencies=[Depends(require_service_key)])
async def delete_user_data(user_id: UUID, db: Db) -> None:
    await service.delete_user_data(db, user_id)
