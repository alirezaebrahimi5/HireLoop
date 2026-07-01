"""Recruiter pipeline — org-wide candidate queue and action summary."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate import Candidate
from app.models.compliance import APPEAL_OPEN, Appeal
from app.models.interview import (
    REC_ADVANCE,
    REC_REVIEW,
    STATUS_COMPLETED,
    STATUS_IN_PROGRESS,
    Interview,
)
from app.models.job import Job


async def pipeline_summary(session: AsyncSession, org_id: int) -> dict:
    job_ids = list(
        await session.scalars(select(Job.id).where(Job.organization_id == org_id))
    )
    if not job_ids:
        return _empty_summary()

    base = Interview.job_id.in_(job_ids)
    now = datetime.now(UTC)
    week_end = now + timedelta(days=7)

    in_progress = await session.scalar(
        select(func.count()).select_from(Interview).where(base, Interview.status == STATUS_IN_PROGRESS)
    )
    needs_decision = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(
            base,
            Interview.status == STATUS_COMPLETED,
            Interview.recommendation.in_([REC_ADVANCE, REC_REVIEW]),
            Interview.final_decision.is_(None),
        )
    )
    open_appeals = await session.scalar(
        select(func.count())
        .select_from(Appeal)
        .join(Interview, Appeal.interview_id == Interview.id)
        .where(Interview.job_id.in_(job_ids), Appeal.status == APPEAL_OPEN)
    )
    integrity_review = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(
            base,
            Interview.status == STATUS_COMPLETED,
            Interview.integrity_score.is_not(None),
            Interview.integrity_score < 55,
        )
    )
    scheduled_soon = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(
            base,
            Interview.scheduled_at.is_not(None),
            Interview.scheduled_at >= now,
            Interview.scheduled_at <= week_end,
        )
    )
    advance_ready = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .where(
            base,
            Interview.status == STATUS_COMPLETED,
            Interview.recommendation == REC_ADVANCE,
            Interview.final_decision.is_(None),
        )
    )

    return {
        "in_progress": in_progress or 0,
        "needs_decision": needs_decision or 0,
        "open_appeals": open_appeals or 0,
        "integrity_review": integrity_review or 0,
        "scheduled_this_week": scheduled_soon or 0,
        "advance_ready": advance_ready or 0,
    }


async def list_pipeline_candidates(
    session: AsyncSession,
    org_id: int,
    *,
    page: int,
    page_size: int,
    job_id: int | None = None,
    status: str | None = None,
    recommendation: str | None = None,
    needs_action: bool = False,
    integrity_flagged: bool = False,
    q: str | None = None,
) -> tuple[list[dict], int]:
    job_filter = Job.organization_id == org_id
    if job_id is not None:
        job_filter = job_filter & (Job.id == job_id)

    stmt = (
        select(Interview, Candidate, Job)
        .join(Candidate, Interview.candidate_id == Candidate.id)
        .join(Job, Interview.job_id == Job.id)
        .where(job_filter)
        .order_by(Interview.created_at.desc())
    )

    if status:
        stmt = stmt.where(Interview.status == status)
    if recommendation:
        stmt = stmt.where(Interview.recommendation == recommendation)
    if needs_action:
        stmt = stmt.where(
            or_(
                Interview.status == STATUS_IN_PROGRESS,
                and_(
                    Interview.status == STATUS_COMPLETED,
                    Interview.recommendation.in_([REC_ADVANCE, REC_REVIEW]),
                    Interview.final_decision.is_(None),
                ),
                and_(
                    Interview.status == STATUS_COMPLETED,
                    Interview.integrity_score.is_not(None),
                    Interview.integrity_score < 55,
                ),
            )
        )
    if integrity_flagged:
        stmt = stmt.where(
            Interview.integrity_score.is_not(None),
            Interview.integrity_score < 55,
        )
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Candidate.name.ilike(like), Candidate.email.ilike(like), Job.title.ilike(like))
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await session.scalar(count_stmt) or 0

    rows = await session.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    items = []
    for interview, candidate, job in rows.all():
        agent = (interview.video_session or {}).get("agent") or {}
        items.append(
            {
                "interview_id": interview.id,
                "job_id": job.id,
                "job_title": job.title,
                "candidate_name": candidate.name,
                "candidate_email": candidate.email,
                "status": interview.status,
                "recommendation": interview.recommendation,
                "overall_score": interview.overall_score,
                "technical_score": interview.technical_score,
                "soft_score": interview.soft_score,
                "integrity_score": interview.integrity_score,
                "final_decision": interview.final_decision,
                "agent_status": agent.get("status"),
                "meeting_link": interview.meeting_link,
                "scheduled_at": interview.scheduled_at,
                "created_at": interview.created_at,
                "completed_at": interview.completed_at,
            }
        )
    return items, total


def _empty_summary() -> dict:
    return {
        "in_progress": 0,
        "needs_decision": 0,
        "open_appeals": 0,
        "integrity_review": 0,
        "scheduled_this_week": 0,
        "advance_ready": 0,
    }
