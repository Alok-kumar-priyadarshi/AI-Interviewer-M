"""What each route does."""

from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import delete, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

import ai
import other_services
import scoring
from models import AnswerScore, Evaluation
from schemas import AnswerReply, ProgressPoint, ResultReply, ScoringReply

# One request to the AI must stay below the free limit for one minute.
MAX_ANSWERS_PER_REQUEST = 5
MAX_LENGTH_PER_REQUEST = 9000


async def score_next(db: AsyncSession, user_id: UUID, interview_id: UUID) -> ScoringReply:
    """Score a few answers. The browser repeats this until everything is scored."""
    evaluation, answers = await _load(db, user_id, interview_id)
    if evaluation is None:
        await _copy_answers(db, user_id, interview_id)
        evaluation, answers = await _load(db, user_id, interview_id)
    if evaluation is None:
        raise HTTPException(404, "This interview does not exist.")
    waiting = _choose_next([answer for answer in answers if answer.score is None])
    if waiting:
        found = await ai.mark_answers(waiting)
        for answer in waiting:
            # An answer that the AI left out keeps waiting for the next request.
            if answer.number in found:
                answer.marks = scoring.check_marks(
                    answer.key_points, found[answer.number], answer.answer or ""
                )
                answer.score = scoring.score_answer(answer.key_points, answer.marks)
        if all(answer.score is None for answer in waiting):
            raise HTTPException(503, "The AI is busy. Scoring continues soon.")
        await db.commit()

    scores = [answer.score for answer in answers if answer.score is not None]
    if len(scores) == len(answers) and evaluation.overall_score is None:
        evaluation.overall_score = scoring.score_interview(scores)
        await db.commit()
    return ScoringReply(scored=len(scores), total=len(answers))


async def get_result(db: AsyncSession, user_id: UUID, interview_id: UUID) -> ResultReply:
    evaluation, answers = await _load(db, user_id, interview_id)
    if evaluation is None:
        raise HTTPException(404, "There is no result for this interview yet.")
    if evaluation.overall_score is None:
        raise HTTPException(409, "The answers are still being scored.")
    strengths, weak_areas = scoring.find_strengths_and_weak_areas(
        (answer.skill, answer.score or Decimal(0)) for answer in answers
    )
    return ResultReply(
        level=evaluation.level,
        overall_score=float(evaluation.overall_score),
        strengths=strengths,
        weak_areas=weak_areas,
        answers=[
            AnswerReply(
                number=answer.number,
                skill=answer.skill,
                question=answer.question,
                answer=answer.answer,
                score=float(answer.score or 0),
                missed_points=_get_missed_points(answer),
                sample_answer=answer.sample_answer,
            )
            for answer in answers
        ],
    )


async def get_progress(db: AsyncSession, user_id: UUID, level: str) -> list[ProgressPoint]:
    """Only complete interviews of one level, because other scores cannot be compared."""
    query = (
        select(Evaluation)
        .where(
            Evaluation.user_id == user_id,
            Evaluation.level == level,
            Evaluation.counts_for_progress,
            Evaluation.overall_score.is_not(None),
        )
        .order_by(Evaluation.created_at)
    )
    return [
        ProgressPoint(
            interview_id=evaluation.interview_id,
            date=evaluation.created_at,
            score=float(evaluation.overall_score or 0),
        )
        for evaluation in await db.scalars(query)
    ]


async def delete_result(db: AsyncSession, user_id: UUID, interview_id: UUID) -> None:
    await db.execute(
        delete(Evaluation).where(Evaluation.interview_id == interview_id, Evaluation.user_id == user_id)
    )
    await db.commit()


async def delete_user_data(db: AsyncSession, user_id: UUID) -> None:
    await db.execute(delete(Evaluation).where(Evaluation.user_id == user_id))
    await db.commit()


async def _load(
    db: AsyncSession, user_id: UUID, interview_id: UUID
) -> tuple[Evaluation | None, list[AnswerScore]]:
    query = (
        select(Evaluation, AnswerScore)
        .outerjoin(AnswerScore)
        .where(Evaluation.interview_id == interview_id, Evaluation.user_id == user_id)
        .order_by(AnswerScore.number)
    )
    rows = (await db.execute(query)).all()
    return (rows[0][0] if rows else None), [answer for _, answer in rows if answer]


async def _copy_answers(db: AsyncSession, user_id: UUID, interview_id: UUID) -> None:
    """Get the answers from the Interview service. Skipped questions score 0 right away."""
    interview = await other_services.get_answers(user_id, interview_id)
    new_evaluation = insert(Evaluation).values(
        interview_id=interview_id,
        user_id=user_id,
        level=interview.level,
        counts_for_progress=not interview.ended_early,
    )
    answers = [
        {
            **answer.model_dump(),
            "interview_id": interview_id,
            "number": number,
            "score": None if answer.answer else Decimal(0),
        }
        for number, answer in enumerate(interview.answers, 1)
    ]
    try:
        # In one statement, so a result never exists without its answers.
        if answers:
            new_evaluation = insert(AnswerScore).values(answers).add_cte(new_evaluation.cte("evaluation"))
        await db.execute(new_evaluation)
        await db.commit()
    except IntegrityError:
        await db.rollback()  # The result page is open in two tabs, and the other one was faster


def _choose_next(waiting: list[AnswerScore]) -> list[AnswerScore]:
    """As many answers as fit into one request, and at least one."""
    chosen: list[AnswerScore] = []
    length = 0
    for answer in waiting[:MAX_ANSWERS_PER_REQUEST]:
        length += len(answer.answer or "")
        if chosen and length > MAX_LENGTH_PER_REQUEST:
            break
        chosen.append(answer)
    return chosen


def _get_missed_points(answer: AnswerScore) -> list[str]:
    credits = {mark["id"]: mark["credit"] for mark in answer.marks or []}
    return [point["text"] for point in answer.key_points if credits.get(point["id"], "none") == "none"]
