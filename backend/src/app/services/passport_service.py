"""Issue Interview Passports from completed interviews."""

from __future__ import annotations

import secrets

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate import Candidate
from app.models.interview import STATUS_COMPLETED, Interview
from app.models.job import Job
from app.models.passport import Passport
from app.services import audit


class PassportError(Exception):
    """Raised when a passport cannot be issued."""


async def issue_passport(
    session: AsyncSession, interview: Interview, job: Job, candidate: Candidate
) -> Passport:
    if interview.status != STATUS_COMPLETED or interview.overall_score is None:
        raise PassportError("Passport can only be issued from a completed interview.")

    passport = Passport(
        token=secrets.token_urlsafe(24),
        candidate_email=candidate.email,
        candidate_name=candidate.name,
        source_interview_id=interview.id,
        job_title=job.title,
        overall_score=interview.overall_score,
        recommendation=interview.recommendation,
        criteria_scores=interview.criteria_scores,
        consent=True,
    )
    session.add(passport)
    await audit.record(
        session,
        actor="candidate",
        action="passport.issued",
        interview_id=interview.id,
        commit=False,
    )
    await session.commit()
    await session.refresh(passport)
    return passport
