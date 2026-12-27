"""Calculates scores. The AI only says which key points it found, and never gives a score itself."""

from collections.abc import Iterable
from decimal import Decimal
from typing import Any

CREDIT = {"full": Decimal(1), "partial": Decimal("0.5"), "none": Decimal(0)}
STRONG_FROM = 7
WEAK_BELOW = 5


def check_marks(
    key_points: list[dict[str, Any]], found: dict[int, tuple[str, str]], answer: str
) -> list[dict[str, Any]]:
    """Give credit for a key point only if its quote is really in the answer.

    `found` has the credit and the quote for each key point ID.
    """
    marks = []
    for point in key_points:
        credit, quote = found.get(point["id"], ("none", ""))
        if not _is_quoted(quote, answer):
            credit = "none"
        marks.append({"id": point["id"], "credit": credit})
    return marks


def score_answer(key_points: list[dict[str, Any]], marks: list[dict[str, Any]]) -> Decimal:
    """From 0 to 10. A key point with a higher weight counts more."""
    credits = {mark["id"]: CREDIT[mark["credit"]] for mark in marks}
    total = sum(point["weight"] for point in key_points)
    reached = sum(point["weight"] * credits.get(point["id"], Decimal(0)) for point in key_points)
    return round(10 * Decimal(reached) / total, 2) if total else Decimal(0)


def score_interview(scores: list[Decimal]) -> Decimal:
    """From 0 to 100. Skipped questions are in the list with a 0."""
    return round(10 * sum(scores, Decimal(0)) / len(scores), 2) if scores else Decimal(0)


def find_strengths_and_weak_areas(skill_scores: Iterable[tuple[str, Decimal]]) -> tuple[list[str], list[str]]:
    by_skill: dict[str, list[Decimal]] = {}
    for skill, score in skill_scores:
        by_skill.setdefault(skill, []).append(score)
    averages = {skill: sum(scores, Decimal(0)) / len(scores) for skill, scores in by_skill.items()}
    strong = [skill for skill, average in averages.items() if average >= STRONG_FROM]
    weak = [skill for skill, average in averages.items() if average < WEAK_BELOW]
    return strong, weak


def _is_quoted(quote: str, answer: str) -> bool:
    words = _words(quote)
    return bool(words) and f" {words} " in f" {_words(answer)} "


def _words(text: str) -> str:
    """Only words, so that capitals and punctuation make no difference."""
    return " ".join("".join(c if c.isalnum() else " " for c in text.lower()).split())
