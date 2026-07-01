"""Org-wide analytics for the Analyze dashboard."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.compliance import APPEAL_OPEN, Appeal, CandidateDemographic
from app.models.interview import (
    REC_ADVANCE,
    REC_REJECT,
    REC_REVIEW,
    STATUS_COMPLETED,
    STATUS_IN_PROGRESS,
    Interview,
)
from app.models.job import Job
from app.models.outcome import Outcome
from app.models.passport import Passport
from app.services.adverse_impact import analyze_job
from app.services.validity import analyze_job_validity


async def org_overview(session: AsyncSession, org_id: int) -> dict:
    settings = get_settings()
    jobs = list(
        await session.scalars(select(Job).where(Job.organization_id == org_id).order_by(Job.title))
    )
    job_ids = [j.id for j in jobs]

    if not job_ids:
        return _empty_overview(settings.ai_provider)

    total_interviews = await session.scalar(
        select(func.count()).select_from(Interview).where(Interview.job_id.in_(job_ids))
    )
    completed = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(Interview.job_id.in_(job_ids), Interview.status == STATUS_COMPLETED)
    )
    in_progress = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(Interview.job_id.in_(job_ids), Interview.status == STATUS_IN_PROGRESS)
    )
    avg_score = await session.scalar(
        select(func.avg(Interview.overall_score)).where(
            Interview.job_id.in_(job_ids), Interview.overall_score.is_not(None)
        )
    )
    advance = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(Interview.job_id.in_(job_ids), Interview.recommendation == REC_ADVANCE)
    )
    review = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(Interview.job_id.in_(job_ids), Interview.recommendation == REC_REVIEW)
    )
    reject = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(Interview.job_id.in_(job_ids), Interview.recommendation == REC_REJECT)
    )
    outcomes = await session.scalar(
        select(func.count())
        .select_from(Outcome)
        .join(Interview, Outcome.interview_id == Interview.id)
        .where(Interview.job_id.in_(job_ids))
    )
    demographics = await session.scalar(
        select(func.count())
        .select_from(CandidateDemographic)
        .join(Interview, CandidateDemographic.interview_id == Interview.id)
        .where(Interview.job_id.in_(job_ids))
    )
    passports = await session.scalar(
        select(func.count())
        .select_from(Passport)
        .join(Interview, Passport.source_interview_id == Interview.id)
        .where(Interview.job_id.in_(job_ids))
    )
    open_appeals = await session.scalar(
        select(func.count())
        .select_from(Appeal)
        .join(Interview, Appeal.interview_id == Interview.id)
        .where(Interview.job_id.in_(job_ids), Appeal.status == APPEAL_OPEN)
    )

    job_rows = []
    validity_correlations: list[float] = []
    adverse_flags = 0

    for job in jobs:
        count = await session.scalar(
            select(func.count()).select_from(Interview).where(Interview.job_id == job.id)
        )
        job_avg = await session.scalar(
            select(func.avg(Interview.overall_score)).where(
                Interview.job_id == job.id, Interview.overall_score.is_not(None)
            )
        )
        validity = await analyze_job_validity(session, job.id)
        impact = await analyze_job(session, job.id)
        if validity.get("overall_correlation") is not None and validity.get("sufficient"):
            validity_correlations.append(float(validity["overall_correlation"]))
        if impact.get("attributes"):
            for attr in impact["attributes"]:
                if attr.get("has_adverse_impact"):
                    adverse_flags += 1
                    break

        job_rows.append(
            {
                "job_id": job.id,
                "title": job.title,
                "vertical": job.vertical,
                "candidate_count": count or 0,
                "avg_score": round(float(job_avg), 1) if job_avg else None,
                "validity_correlation": validity.get("overall_correlation"),
                "validity_sufficient": validity.get("sufficient", False),
                "has_adverse_impact": any(
                    a.get("has_adverse_impact") for a in (impact.get("attributes") or [])
                ),
            }
        )

    avg_validity = (
        round(sum(validity_correlations) / len(validity_correlations), 3)
        if validity_correlations
        else None
    )

    ai_mode = (
        "mock (offline heuristic)"
        if settings.ai_provider == "heuristic"
        else settings.ai_provider
    )
    return {
        "ai_provider": settings.ai_provider,
        "ai_mode": ai_mode,
        "summary": {
            "jobs": len(jobs),
            "interviews": total_interviews or 0,
            "completed": completed or 0,
            "in_progress": in_progress or 0,
            "avg_score": round(float(avg_score), 1) if avg_score else None,
            "outcomes_recorded": outcomes or 0,
            "demographics_captured": demographics or 0,
            "passports_issued": passports or 0,
            "open_appeals": open_appeals or 0,
            "jobs_with_adverse_impact": adverse_flags,
            "avg_validity_correlation": avg_validity,
        },
        "funnel": {
            "advance": advance or 0,
            "review": review or 0,
            "reject": reject or 0,
        },
        "jobs": job_rows,
    }


def _empty_overview(ai_provider: str) -> dict:
    return {
        "ai_provider": ai_provider,
        "ai_mode": "mock (offline heuristic)" if ai_provider == "heuristic" else ai_provider,
        "summary": {
            "jobs": 0,
            "interviews": 0,
            "completed": 0,
            "in_progress": 0,
            "avg_score": None,
            "outcomes_recorded": 0,
            "demographics_captured": 0,
            "passports_issued": 0,
            "open_appeals": 0,
            "jobs_with_adverse_impact": 0,
            "avg_validity_correlation": None,
        },
        "funnel": {"advance": 0, "review": 0, "reject": 0},
        "jobs": [],
    }
