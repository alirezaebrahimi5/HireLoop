"""ROI metrics for recruiter analytics dashboard."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.interview import REC_ADVANCE, STATUS_COMPLETED, Interview
from app.models.job import Job


async def roi_metrics(session: AsyncSession, org_id: int) -> dict:
    settings = get_settings()
    job_ids = list(
        await session.scalars(select(Job.id).where(Job.organization_id == org_id))
    )
    if not job_ids:
        return _empty()

    completed = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(Interview.job_id.in_(job_ids), Interview.status == STATUS_COMPLETED)
    ) or 0
    advanced = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(
            Interview.job_id.in_(job_ids),
            Interview.status == STATUS_COMPLETED,
            Interview.recommendation == REC_ADVANCE,
        )
    ) or 0
    in_progress = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(Interview.job_id.in_(job_ids), Interview.status == "in_progress")
    ) or 0

    minutes_saved = completed * settings.roi_minutes_per_manual_screen
    hours_saved = round(minutes_saved / 60, 1)
    advance_rate = round((advanced / completed) * 100, 1) if completed else 0.0
    cost_per_screen = 99 / max(completed, 1) if completed else None

    return {
        "completed_interviews": completed,
        "advanced_candidates": advanced,
        "in_progress": in_progress,
        "advance_rate_pct": advance_rate,
        "estimated_hours_saved": hours_saved,
        "minutes_per_manual_screen": settings.roi_minutes_per_manual_screen,
        "estimated_cost_per_screen_usd": round(cost_per_screen, 2) if cost_per_screen else None,
        "headline": (
            f"~{hours_saved} recruiter hours saved vs manual phone screens"
            if completed
            else "Run interviews to see ROI estimates"
        ),
    }


def _empty() -> dict:
    return {
        "completed_interviews": 0,
        "advanced_candidates": 0,
        "in_progress": 0,
        "advance_rate_pct": 0.0,
        "estimated_hours_saved": 0.0,
        "minutes_per_manual_screen": 45,
        "estimated_cost_per_screen_usd": None,
        "headline": "Run interviews to see ROI estimates",
    }
