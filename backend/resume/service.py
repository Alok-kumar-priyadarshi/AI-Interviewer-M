"""What each route does."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import storage
from fastapi import HTTPException
from sqlalchemy import delete, func, insert, literal, select, union_all, update
from sqlalchemy.ext.asyncio import AsyncSession

import ai
import files
import local_models
from models import Resume, ResumeChunk
from schemas import ResumePart

MAX_UPLOADS_PER_DAY = 5
STORAGE_PROBLEM = "The file storage cannot be reached. Please try again later."

logger = logging.getLogger(__name__)


async def upload(db: AsyncSession, user_id: UUID, file_name: str, data: bytes) -> Resume:
    """Check the file, keep the original in the storage and the text in the database."""
    since = datetime.now(UTC) - timedelta(days=1)
    uploads = await db.scalar(
        select(func.count()).select_from(Resume).where(Resume.user_id == user_id, Resume.created_at > since)
    )
    if uploads >= MAX_UPLOADS_PER_DAY:
        raise HTTPException(429, "You can upload 5 resumes a day. Please try again tomorrow.")

    try:
        file_type, content = await asyncio.to_thread(files.read_resume, data)
    except files.FileProblem as problem:
        raise HTTPException(problem.status, problem.message) from problem

    resume = Resume(
        id=uuid4(),
        user_id=user_id,
        file_name=file_name[:200],
        file_type=file_type,
        content=content,
        status="uploaded",
        has_file=storage.is_connected(),
    )
    if resume.has_file:
        try:
            # Named by ID, so the storage never shows whose resume it is.
            await storage.upload(str(resume.id), file_type, data)
        except storage.StorageError as error:
            logger.exception("Upload to the storage failed")
            raise HTTPException(503, STORAGE_PROBLEM) from error
    db.add(resume)
    await db.commit()
    return resume


async def process(db: AsyncSession, user_id: UUID, resume_id: UUID) -> Resume:
    """Prepare the resume for interviews. If a step fails, it can simply be repeated."""
    resume = await get_resume(db, user_id, resume_id)
    if resume.status != "uploaded":
        return resume

    chunks = files.split_into_chunks(resume.content)
    safe_chunks = await asyncio.to_thread(_without_injections, chunks)
    if len(safe_chunks) < len(chunks) / 2:
        await _delete_file(resume)
        resume.has_file = False
        resume.status = "rejected"
        await db.commit()
        return resume

    embeddings = await asyncio.to_thread(local_models.embed_texts, safe_chunks)
    profile = await ai.create_profile("".join(safe_chunks))

    # In one statement, so a resume is never ready without its parts. Parts of an earlier attempt, or of
    # another tab, are replaced.
    parts = [
        {"id": uuid4(), "resume_id": resume.id, "content": content, "embedding": embedding}
        for content, embedding in zip(safe_chunks, embeddings, strict=True)
    ]
    await db.execute(
        update(Resume)
        .where(Resume.id == resume.id)
        .values(profile=profile.model_dump(), status="ready")
        .add_cte(
            delete(ResumeChunk).where(ResumeChunk.resume_id == resume.id).cte("old_parts"),
            insert(ResumeChunk).values(parts).cte("new_parts"),
        )
        .execution_options(synchronize_session=False)
    )
    await db.commit()
    await db.refresh(resume)
    return resume


async def list_resumes(db: AsyncSession, user_id: UUID) -> list[Resume]:
    query = select(Resume).where(Resume.user_id == user_id).order_by(Resume.created_at.desc())
    return list(await db.scalars(query))


async def get_resume(db: AsyncSession, user_id: UUID, resume_id: UUID) -> Resume:
    resume = await db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id))
    if resume is None:
        raise HTTPException(404, "This resume does not exist.")
    return resume


async def download(db: AsyncSession, user_id: UUID, resume_id: UUID) -> tuple[Resume, bytes]:
    resume = await get_resume(db, user_id, resume_id)
    if not resume.has_file:
        raise HTTPException(404, "The original file was not kept.")
    try:
        return resume, await storage.download(str(resume.id))
    except storage.StorageError as error:
        logger.exception("Download from the storage failed")
        raise HTTPException(503, STORAGE_PROBLEM) from error


async def delete_resume(db: AsyncSession, user_id: UUID, resume_id: UUID) -> None:
    resume = await get_resume(db, user_id, resume_id)
    await _delete_file(resume)
    await db.execute(delete(Resume).where(Resume.id == resume.id))
    await db.commit()


async def delete_user_data(db: AsyncSession, user_id: UUID) -> None:
    resumes = await list_resumes(db, user_id)
    await asyncio.gather(*(_delete_file(resume) for resume in resumes))
    await db.execute(delete(Resume).where(Resume.user_id == user_id))
    await db.commit()


async def find_parts(db: AsyncSession, user_id: UUID, resume_id: UUID, skills: list[str]) -> list[ResumePart]:
    """For each skill, find the part of the resume that is closest in meaning."""
    await get_resume(db, user_id, resume_id)
    if not skills:
        return []
    vectors = await asyncio.to_thread(lambda: [local_models.embed_search(skill) for skill in skills])
    closest = [
        select(literal(number).label("number"), ResumeChunk.content)
        .where(ResumeChunk.resume_id == resume_id)
        .order_by(ResumeChunk.embedding.cosine_distance(vector))
        .limit(1)
        .subquery()
        for number, vector in enumerate(vectors)
    ]
    found = await db.execute(union_all(*(select(part) for part in closest)))
    return [ResumePart(skill=skills[number], text=text) for number, text in sorted(found.all())]


def _without_injections(chunks: list[str]) -> list[str]:
    return [chunk for chunk in chunks if not local_models.contains_injection(chunk)]


async def _delete_file(resume: Resume) -> None:
    if not resume.has_file:
        return
    try:
        await storage.delete(str(resume.id))
    except storage.StorageError as error:
        logger.exception("Deleting from the storage failed")
        raise HTTPException(503, STORAGE_PROBLEM) from error
