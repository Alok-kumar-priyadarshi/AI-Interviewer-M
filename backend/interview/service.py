"""What each route does."""

import asyncio
import logging
import random
from datetime import UTC, datetime, timedelta
from typing import Any, NoReturn
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import Update, delete, func, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

import ai
import other_services
from models import Interview, Question
from schemas import FinishedAnswer, FinishedInterview, InterviewReply

# Number of general questions and of questions about the resume
QUESTION_COUNTS = {"easy": (5, 0), "medium": (5, 5), "hard": (5, 5)}
SKILLS_PER_INTERVIEW = 5
MAX_FOLLOW_UPS = 5
FOLLOW_UP_TIME_LIMIT = 6  # Seconds. The user is waiting for the next question
MAX_INTERVIEWS_PER_HOUR = 5
EARLIER_QUESTIONS_IN_PROMPT = 40

# Main questions in order, each one directly followed by its follow-up
QUESTION_ORDER = (Question.position, Question.kind == "follow_up")

logger = logging.getLogger(__name__)


async def start(db: AsyncSession, user_id: UUID, resume_id: UUID, level: str) -> InterviewReply:
    """Create an interview with all its main questions, so an AI problem cannot stop it halfway."""
    await _check_start_allowed(db, user_id)
    earlier = await _get_earlier_questions(db, user_id)

    profile = await other_services.get_profile(user_id, resume_id)
    # Different skills each time keep interviews from being alike.
    skills = profile["skills"] or [profile["role"]]
    skills = random.sample(skills, min(SKILLS_PER_INTERVIEW, len(skills)))
    general_count, resume_count = QUESTION_COUNTS[level]
    parts = await other_services.find_resume_parts(user_id, resume_id, skills) if resume_count else []

    general, about_resume = await _create_questions(
        level, profile, skills, parts, earlier, general_count, resume_count
    )
    interview = Interview(id=uuid4(), role=profile["role"], level=level, status="in_progress")
    kinds = ["general"] * general_count + ["resume"] * resume_count
    questions = [
        _to_question(interview.id, position, kind, new.skill, new)
        for position, (kind, new) in enumerate(zip(kinds, general + about_resume, strict=True), 1)
    ]
    new_interview = insert(Interview).values(
        id=interview.id,
        user_id=user_id,
        resume_id=resume_id,
        role=interview.role,
        level=level,
        status=interview.status,
    )
    try:
        # In one statement, so an interview never exists without its questions.
        await db.execute(insert(Question).values(questions).add_cte(new_interview.cte("new_interview")))
        await db.commit()
    except IntegrityError:
        await db.rollback()
        _refuse_second_interview()
    return _describe(interview, [Question(**question) for question in questions])


async def get(db: AsyncSession, user_id: UUID, interview_id: UUID) -> InterviewReply:
    interview, questions = await _load(db, user_id, interview_id)
    if interview.status == "in_progress" and all(question.finished_at for question in questions):
        await _complete(db, interview)  # The last answer was saved, but then something stopped the service
    return _describe(interview, questions)


async def list_interviews(db: AsyncSession, user_id: UUID) -> list[Interview]:
    query = select(Interview).where(Interview.user_id == user_id).order_by(Interview.created_at.desc())
    return list(await db.scalars(query))


async def answer(
    db: AsyncSession, user_id: UUID, interview_id: UUID, question_id: UUID, text: str
) -> InterviewReply:
    """Save an answer, or a skip if the text is empty, and move to the next question."""
    interview, questions = await _load(db, user_id, interview_id)
    question = next((item for item in questions if item.id == question_id), None)
    if question is None:
        raise HTTPException(404, "This question does not exist.")
    if question.finished_at is not None:
        return _describe(interview, questions)  # The same answer was sent twice
    waiting = [item for item in questions if item.finished_at is None]
    if interview.status != "in_progress" or waiting[0] is not question:
        raise HTTPException(409, "This is not the current question. Please reload the page.")

    wants_follow_up = (
        bool(text)
        and interview.level == "hard"
        and question.kind != "follow_up"
        and sum(item.kind == "follow_up" for item in questions) < MAX_FOLLOW_UPS
    )
    now = datetime.now(UTC)
    # Only if it is still empty, so the same answer sent twice at the same moment counts once.
    save = (
        update(Question)
        .where(Question.id == question.id, Question.finished_at.is_(None))
        .values(answer=text or None, finished_at=now)
        .execution_options(synchronize_session=False)
    )
    is_last = len(waiting) == 1 and not wants_follow_up
    if is_last:
        save = save.add_cte(_end(interview.id, "completed", now).cte("completed"))
    saved = await db.execute(save)
    await db.commit()  # From here, the answer is safe
    question.finished_at = now
    if is_last:
        interview.status = "completed"
    elif wants_follow_up and saved.rowcount:
        follow_up = await _create_follow_up(db, user_id, question, text)
        if follow_up:
            questions.insert(questions.index(question) + 1, follow_up)
        elif len(waiting) == 1:
            await _complete(db, interview)
    return _describe(interview, questions)


async def finish(db: AsyncSession, user_id: UUID, interview_id: UUID) -> InterviewReply:
    """End the interview early."""
    interview, questions = await _load(db, user_id, interview_id)
    if interview.status == "in_progress":
        await db.execute(_end(interview.id, "ended_early", datetime.now(UTC)))
        await db.commit()
        interview.status = "ended_early"
    return _describe(interview, questions)


async def delete_interview(db: AsyncSession, user_id: UUID, interview_id: UUID) -> None:
    interview, _ = await _load(db, user_id, interview_id)
    # The result goes first. If that fails, the interview is still there and the user can try again.
    await other_services.delete_result(user_id, interview_id)
    await db.execute(delete(Interview).where(Interview.id == interview.id))
    await db.commit()


async def delete_user_data(db: AsyncSession, user_id: UUID) -> None:
    await db.execute(delete(Interview).where(Interview.user_id == user_id))
    await db.commit()


async def get_answers(db: AsyncSession, user_id: UUID, interview_id: UUID) -> FinishedInterview:
    """For the Evaluation service."""
    interview, questions = await _load(db, user_id, interview_id)
    if interview.status == "in_progress":
        raise HTTPException(409, "This interview is not finished yet.")
    return FinishedInterview(
        level=interview.level,
        ended_early=interview.status == "ended_early",
        answers=[
            FinishedAnswer(
                question_id=question.id,
                skill=question.skill,
                question=question.question,
                key_points=question.key_points,
                sample_answer=question.sample_answer,
                answer=question.answer,
            )
            for question in questions
            if question.finished_at
        ],
    )


async def _check_start_allowed(db: AsyncSession, user_id: UUID) -> None:
    last_hour = datetime.now(UTC) - timedelta(hours=1)
    count = func.count(Interview.id)
    query = select(
        count.filter(Interview.status == "in_progress"), count.filter(Interview.created_at > last_hour)
    ).where(Interview.user_id == user_id)
    unfinished, started = (await db.execute(query)).one()
    if unfinished:
        _refuse_second_interview()
    if started >= MAX_INTERVIEWS_PER_HOUR:
        raise HTTPException(429, "You started 5 interviews in the last hour. Please take a break.")


def _refuse_second_interview() -> NoReturn:
    raise HTTPException(409, "Finish your current interview first.")


async def _load(db: AsyncSession, user_id: UUID, interview_id: UUID) -> tuple[Interview, list[Question]]:
    """The interview with all its questions in order."""
    query = (
        select(Interview, Question)
        .join(Question)
        .where(Interview.id == interview_id, Interview.user_id == user_id)
        .order_by(*QUESTION_ORDER)
    )
    rows = (await db.execute(query)).all()
    if not rows:
        raise HTTPException(404, "This interview does not exist.")
    return rows[0][0], [question for _, question in rows]


async def _complete(db: AsyncSession, interview: Interview) -> None:
    await db.execute(_end(interview.id, "completed", datetime.now(UTC)))
    await db.commit()
    interview.status = "completed"


def _end(interview_id: UUID, status: str, now: datetime) -> Update:
    return (
        update(Interview)
        .where(Interview.id == interview_id, Interview.status == "in_progress")
        .values(status=status, finished_at=now)
        .execution_options(synchronize_session=False)
    )


def _describe(interview: Interview, questions: list[Question]) -> InterviewReply:
    """The current state for the browser."""
    waiting = [question for question in questions if question.finished_at is None]
    if interview.status != "in_progress":
        waiting = []
    return InterviewReply.of(interview, sum(QUESTION_COUNTS[interview.level]), waiting)


async def _get_earlier_questions(db: AsyncSession, user_id: UUID) -> list[str]:
    """Everything this user was ever asked, the newest first."""
    query = (
        select(Question.question)
        .join(Interview)
        .where(Interview.user_id == user_id)
        .order_by(Interview.created_at.desc())
    )
    return list(await db.scalars(query))


async def _create_questions(
    level: str,
    profile: dict,
    skills: list[str],
    parts: list[str],
    earlier: list[str],
    general_count: int,
    resume_count: int,
) -> tuple[list[ai.NewQuestion], list[ai.NewQuestion]]:
    """Ask for questions, leave out repeats, and ask once more for what is missing."""
    used = {_normalise(question) for question in earlier}
    general: list[ai.NewQuestion] = []
    about_resume: list[ai.NewQuestion] = []
    for _ in range(2):
        created = [new.question for new in general + about_resume]
        new_questions = await ai.create_questions(
            level=level,
            profile=profile,
            skills=skills,
            resume_parts=parts,
            earlier_questions=created + earlier[:EARLIER_QUESTIONS_IN_PROMPT],
            general_count=general_count - len(general),
            resume_count=resume_count - len(about_resume),
        )
        _add_new(general, new_questions.general, general_count, used)
        _add_new(about_resume, new_questions.resume, resume_count, used)
        if len(general) == general_count and len(about_resume) == resume_count:
            return general, about_resume
    logger.warning("The AI did not create enough different questions")
    raise HTTPException(503, "The questions could not be created. Please try again.")


def _add_new(target: list[ai.NewQuestion], new: list[ai.NewQuestion], count: int, used: set[str]) -> None:
    for item in new:
        key = _normalise(item.question)
        if len(target) < count and key and key not in used and item.key_points:
            used.add(key)
            target.append(item)


def _normalise(question: str) -> str:
    """The same question with other capitals, spaces or punctuation is still the same question."""
    return "".join(character for character in question.lower() if character.isalnum())


async def _create_follow_up(
    db: AsyncSession, user_id: UUID, question: Question, answer: str
) -> Question | None:
    """Save a follow-up if it is useful. Without one, the interview simply goes on."""

    async def ask() -> ai.FollowUp | None:
        try:
            async with asyncio.timeout(FOLLOW_UP_TIME_LIMIT):
                return await ai.create_follow_up(question.question, question.key_points, answer)
        except (TimeoutError, HTTPException):
            logger.warning("No follow-up was created")
            return None

    # Only the AI has a time limit. A database query that is stopped halfway would break the connection.
    new, earlier = await asyncio.gather(ask(), _get_earlier_questions(db, user_id))
    used = {_normalise(text) for text in earlier}
    if not new or not new.needed or not new.key_points or _normalise(new.question) in {"", *used}:
        return None
    follow_up = _to_question(question.interview_id, question.position, "follow_up", question.skill, new)
    await db.execute(insert(Question).values(follow_up))
    await db.commit()
    return Question(**follow_up)


def _to_question(
    interview_id: UUID, position: int, kind: str, skill: str, new: ai.NewQuestion | ai.FollowUp
) -> dict[str, Any]:
    return {
        "id": uuid4(),
        "interview_id": interview_id,
        "position": position,
        "kind": kind,
        "skill": skill,
        "question": new.question,
        "key_points": [
            {"id": number, **point.model_dump()} for number, point in enumerate(new.key_points, 1)
        ],
        "sample_answer": new.sample_answer,
    }
