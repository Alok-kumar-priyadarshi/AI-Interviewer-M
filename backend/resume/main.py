"""Resume service: resume files, job profiles, and finding the right parts of a resume."""

from urllib.parse import quote
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Response, UploadFile

import files
import service
from auth import UserId, require_service_key
from database import Db, open_connections
from schemas import Profile, ResumeReply, SearchReply, SearchRequest

app = FastAPI(title="Resume service", lifespan=open_connections)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/resumes", status_code=201)
async def upload(file: UploadFile, user_id: UserId, db: Db) -> ResumeReply:
    data = await file.read(files.MAX_FILE_SIZE + 1)
    return ResumeReply.of(await service.upload(db, user_id, file.filename or "resume", data))


@app.post("/api/resumes/{resume_id}/process")
async def process(resume_id: UUID, user_id: UserId, db: Db) -> ResumeReply:
    return ResumeReply.of(await service.process(db, user_id, resume_id))


@app.get("/api/resumes")
async def list_resumes(user_id: UserId, db: Db) -> list[ResumeReply]:
    return [ResumeReply.of(resume) for resume in await service.list_resumes(db, user_id)]


@app.get("/api/resumes/{resume_id}/file")
async def download(resume_id: UUID, user_id: UserId, db: Db) -> Response:
    resume, data = await service.download(db, user_id, resume_id)
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(resume.file_name)}",
        "X-Content-Type-Options": "nosniff",
    }
    return Response(data, media_type=resume.file_type, headers=headers)


@app.delete("/api/resumes/{resume_id}", status_code=204)
async def delete_resume(resume_id: UUID, user_id: UserId, db: Db) -> None:
    await service.delete_resume(db, user_id, resume_id)


# Only for other services


@app.get("/internal/resumes/{resume_id}", dependencies=[Depends(require_service_key)])
async def show_profile(resume_id: UUID, user_id: UUID, db: Db) -> Profile:
    resume = await service.get_resume(db, user_id, resume_id)
    if resume.status != "ready":
        raise HTTPException(409, "This resume is not ready yet.")
    return Profile.model_validate(resume.profile)


@app.post("/internal/resumes/{resume_id}/search", dependencies=[Depends(require_service_key)])
async def search(resume_id: UUID, data: SearchRequest, db: Db) -> SearchReply:
    return SearchReply(parts=await service.find_parts(db, data.user_id, resume_id, data.skills))


@app.delete("/internal/users/{user_id}", status_code=204, dependencies=[Depends(require_service_key)])
async def delete_user_data(user_id: UUID, db: Db) -> None:
    await service.delete_user_data(db, user_id)
