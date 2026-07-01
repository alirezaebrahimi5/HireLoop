"""Autonomous hiring agent — invite, interview, score, schedule, notify."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.base import SessionLocal, utcnow
from app.models.candidate import Candidate
from app.models.interview import STATUS_COMPLETED, Interview
from app.models.job import Job
from app.models.organization import Organization
from app.services import audit
from app.services.ai.candidate_simulator import generate_answer
from app.services.interview_service import record_consent, submit_answer
from app.services.notifications import email as email_service
from app.services.video_session import meet_url_for

logger = get_logger(__name__)

AGENT_ACTOR = "hireloop-agent"


def _set_agent_status(interview: Interview, **fields: Any) -> None:
    vs = dict(interview.video_session or {})
    agent = dict(vs.get("agent") or {})
    agent.update(fields)
    vs["agent"] = agent
    interview.video_session = vs


async def send_invite(
    session: AsyncSession,
    interview: Interview,
    job: Job,
    candidate: Candidate,
    org: Organization | None = None,
) -> None:
    meet_url = interview.meeting_link or meet_url_for(interview.id)
    org_name = org.name if org else "HireLoop"
    subject, text, html = email_service.interview_invite_email(
        candidate_name=candidate.name,
        job_title=job.title,
        meet_url=meet_url,
        org_name=org_name,
    )
    await email_service.send_email(
        to=candidate.email, subject=subject, body_text=text, body_html=html
    )
    _set_agent_status(
        interview,
        status="invite_sent",
        invite_sent_at=utcnow().isoformat(),
        meet_url=meet_url,
    )
    await audit.record(
        session,
        actor=AGENT_ACTOR,
        action="agent.invite_sent",
        interview_id=interview.id,
        detail={"to": candidate.email, "meet_url": meet_url},
        commit=False,
    )


async def _run_interview_loop(
    session: AsyncSession, interview: Interview, job: Job
) -> Interview:
    _set_agent_status(interview, status="interviewing", started_at=utcnow().isoformat())
    await session.commit()

    while interview.status != STATUS_COMPLETED:
        last_q: str | None = None
        last_criterion: str | None = None
        for msg in reversed(interview.messages):
            if msg.role == "ai" and msg.criterion:
                last_q = msg.content
                last_criterion = msg.criterion
                break
        answer = generate_answer(last_criterion, last_q)
        await submit_answer(session, interview, job, answer, source="speech")
        row = await session.scalar(
            select(Interview)
            .where(Interview.id == interview.id)
            .options(selectinload(Interview.messages))
        )
        if row is None:  # pragma: no cover
            break
        interview = row
    return interview


async def _notify_completion(
    session: AsyncSession,
    interview: Interview,
    job: Job,
    candidate: Candidate,
    recruiter_email: str | None,
) -> None:
    rec = interview.recommendation or "review"
    score = interview.overall_score

    if interview.scheduled_at and interview.meeting_link and rec == "advance":
        subject, text, html = email_service.schedule_followup_email(
            candidate_name=candidate.name,
            job_title=job.title,
            meet_url=interview.meeting_link,
            scheduled_at=interview.scheduled_at.isoformat(),
        )
        await email_service.send_email(
            to=candidate.email, subject=subject, body_text=text, body_html=html
        )
        await audit.record(
            session,
            actor=AGENT_ACTOR,
            action="agent.schedule_sent",
            interview_id=interview.id,
            detail={"to": candidate.email},
            commit=False,
        )

    if recruiter_email:
        subject, text, html = email_service.recruiter_summary_email(
            recruiter_email=recruiter_email,
            candidate_name=candidate.name,
            job_title=job.title,
            recommendation=rec,
            overall_score=score,
            interview_id=interview.id,
        )
        await email_service.send_email(
            to=recruiter_email, subject=subject, body_text=text, body_html=html
        )

    _set_agent_status(
        interview,
        status="completed",
        completed_at=utcnow().isoformat(),
        recommendation=rec,
        overall_score=score,
    )
    await audit.record(
        session,
        actor=AGENT_ACTOR,
        action="agent.completed",
        interview_id=interview.id,
        detail={"recommendation": rec, "overall_score": score},
        commit=False,
    )
    await session.commit()


async def run_autonomous_pipeline(
    interview_id: int,
    *,
    recruiter_email: str | None = None,
    auto_run: bool | None = None,
) -> None:
    """Background task: email invite, optionally run full interview, notify stakeholders."""
    settings = get_settings()
    auto_run = settings.autonomous_auto_run if auto_run is None else auto_run

    async with SessionLocal() as session:
        try:
            interview = await session.scalar(
                select(Interview)
                .where(Interview.id == interview_id)
                .options(selectinload(Interview.messages))
            )
            if interview is None:
                logger.warning("agent.missing_interview id=%s", interview_id)
                return

            job = await session.get(Job, interview.job_id)
            candidate = await session.get(Candidate, interview.candidate_id)
            if job is None or candidate is None:
                return

            org = await session.get(Organization, job.organization_id)

            await send_invite(session, interview, job, candidate, org)
            await session.commit()

            if not auto_run:
                _set_agent_status(interview, status="waiting_candidate")
                await session.commit()
                logger.info("agent.waiting id=%s", interview_id)
                return

            interview = await record_consent(session, interview)
            interview = await session.scalar(
                select(Interview)
                .where(Interview.id == interview_id)
                .options(selectinload(Interview.messages))
            )
            if interview is None:
                return
            interview = await _run_interview_loop(session, interview, job)
            if interview:
                await _notify_completion(
                    session, interview, job, candidate, recruiter_email
                )
            logger.info("agent.done id=%s", interview_id)
        except Exception:
            logger.exception("agent.failed id=%s", interview_id)
            async with SessionLocal() as err_session:
                itv = await err_session.get(Interview, interview_id)
                if itv:
                    _set_agent_status(itv, status="failed", failed_at=utcnow().isoformat())
                    await err_session.commit()
