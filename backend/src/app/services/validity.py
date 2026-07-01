"""Predictive-validity analysis — does the screening score predict on-the-job outcome?

This closes the loop: correlate each interview's overall score (and each criterion's
score) against the recorded hire outcome. A validated assessment is both the ROI proof
and the legal defensibility argument for the rubric.
"""

from __future__ import annotations

import math

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interview import Interview
from app.models.outcome import Outcome

MIN_SAMPLE = 3


def pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    vx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    vy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if vx == 0 or vy == 0:
        return None
    return round(cov / (vx * vy), 3)


def _outcome_value(o: Outcome) -> float:
    if o.performance_rating is not None:
        return float(o.performance_rating)
    return 100.0 if o.hired else 0.0


def _interpret(r: float | None) -> str:
    if r is None:
        return "insufficient data"
    a = abs(r)
    strength = "strong" if a >= 0.5 else "moderate" if a >= 0.3 else "weak"
    direction = "positive" if r >= 0 else "negative"
    return f"{strength} {direction}"


async def analyze_job_validity(session: AsyncSession, job_id: int) -> dict:
    rows = list(
        await session.execute(
            select(Interview, Outcome)
            .join(Outcome, Outcome.interview_id == Interview.id)
            .where(Interview.job_id == job_id)
        )
    )

    overall_x: list[float] = []
    outcome_y: list[float] = []
    per_criterion: dict[str, tuple[list[float], list[float]]] = {}

    for interview, outcome in rows:
        if interview.overall_score is None:
            continue
        y = _outcome_value(outcome)
        overall_x.append(float(interview.overall_score))
        outcome_y.append(y)
        for c in interview.criteria_scores or []:
            xs, ys = per_criterion.setdefault(c["name"], ([], []))
            xs.append(float(c["score"]))
            ys.append(y)

    overall_r = pearson(overall_x, outcome_y)
    criteria_out = [
        {
            "name": name,
            "correlation": pearson(xs, ys),
            "interpretation": _interpret(pearson(xs, ys)),
            "n": len(xs),
        }
        for name, (xs, ys) in sorted(per_criterion.items())
    ]

    return {
        "job_id": job_id,
        "sample_size": len(overall_x),
        "sufficient": len(overall_x) >= MIN_SAMPLE,
        "overall_correlation": overall_r,
        "interpretation": _interpret(overall_r),
        "criteria": criteria_out,
        "note": (
            "Pearson correlation between screening score and recorded outcome. "
            f"Treat as directional below n={MIN_SAMPLE}."
        ),
    }
