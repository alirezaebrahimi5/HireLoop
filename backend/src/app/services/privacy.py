"""GDPR-style data export and candidate erasure."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate import Candidate
from app.models.compliance import Appeal, AuditLog, CandidateDemographic
from app.models.interview import Interview, Message
from app.models.job import Job
from app.models.outcome import Outcome
from app.models.passport import Passport


async def export_org_data(session: AsyncSession, org_id: int) -> dict:
    jobs = list(await session.scalars(select(Job).where(Job.organization_id == org_id)))
    job_ids = [j.id for j in jobs]
    if not job_ids:
        return {"organization_id": org_id, "jobs": [], "interviews": []}

    interviews = list(
        await session.scalars(select(Interview).where(Interview.job_id.in_(job_ids)))
    )
    rows = []
    for itv in interviews:
        cand = await session.get(Candidate, itv.candidate_id)
        msgs = list(
            await session.scalars(
                select(Message).where(Message.interview_id == itv.id).order_by(Message.order)
            )
        )
        rows.append(
            {
                "interview_id": itv.id,
                "candidate_name": cand.name if cand else None,
                "candidate_email": cand.email if cand else None,
                "status": itv.status,
                "recommendation": itv.recommendation,
                "messages": [
                    {"role": m.role, "content": m.content, "order": m.order} for m in msgs
                ],
            }
        )
    return {
        "organization_id": org_id,
        "jobs": [{"id": j.id, "title": j.title} for j in jobs],
        "interviews": rows,
    }


async def erase_candidate_by_email(
    session: AsyncSession, org_id: int, email: str
) -> dict:
    """Remove candidate PII for interviews under this org (right to erasure)."""
    job_ids = list(
        await session.scalars(select(Job.id).where(Job.organization_id == org_id))
    )
    if not job_ids:
        return {"deleted": 0, "email": email}

    candidates = list(
        await session.scalars(
            select(Candidate)
            .join(Interview, Interview.candidate_id == Candidate.id)
            .where(Interview.job_id.in_(job_ids), Candidate.email == email)
        )
    )
    deleted = 0
    for cand in candidates:
        itvs = list(
            await session.scalars(select(Interview.id).where(Interview.candidate_id == cand.id))
        )
        for iid in itvs:
            await session.execute(delete(Message).where(Message.interview_id == iid))
            await session.execute(delete(CandidateDemographic).where(CandidateDemographic.interview_id == iid))
            await session.execute(delete(Appeal).where(Appeal.interview_id == iid))
            await session.execute(delete(Outcome).where(Outcome.interview_id == iid))
            await session.execute(delete(Passport).where(Passport.source_interview_id == iid))
            await session.execute(delete(AuditLog).where(AuditLog.interview_id == iid))
            await session.execute(delete(Interview).where(Interview.id == iid))
        await session.delete(cand)
        deleted += 1
    await session.commit()
    return {"deleted": deleted, "email": email}
