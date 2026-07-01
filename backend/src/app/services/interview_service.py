"""Core interview loop: start, accept answers, score, decide, schedule."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.base import utcnow
from app.models.candidate import Candidate
from app.models.interview import (
    DECISIONS,
    REC_ADVANCE,
    STATUS_COMPLETED,
    STATUS_IN_PROGRESS,
    Interview,
    Message,
)
from app.models.job import Job
from app.services import audit
from app.services.ai.interviewer import Interviewer, get_interviewer
from app.services.billing.limits import PlanLimitError, check_can_start_interview
from app.services.integrity import analyze_integrity
from app.services.scheduling import schedule_interview_for_org
from app.services.scoring import CriterionResult, aggregate, aggregate_by_skill, decide
from app.services.video_session import (
    MSG_SPEECH,
    append_proctor_events,
    ensure_meet_room,
    increment_utterance,
    join_video_session,
    proctor_events_from_session,
)

logger = get_logger(__name__)


class InterviewError(Exception):
    """Domain error for invalid interview operations."""


async def _next_order(session: AsyncSession, interview_id: int) -> int:
    result = await session.scalar(
        select(func.max(Message.order)).where(Message.interview_id == interview_id)
    )
    return (result + 1) if result is not None else 0


async def start_interview(
    session: AsyncSession,
    job: Job,
    candidate_name: str,
    candidate_email: str,
    resume_text: str | None = None,
    interviewer: Interviewer | None = None,
) -> Interview:
    interviewer = interviewer or get_interviewer()
    try:
        await check_can_start_interview(session, job.organization_id)
    except PlanLimitError:
        raise

    resume = (resume_text or "").strip() or None
    candidate = Candidate(name=candidate_name, email=candidate_email, resume_text=resume)
    session.add(candidate)
    await session.flush()

    interview = Interview(
        job_id=job.id,
        candidate_id=candidate.id,
        status=STATUS_IN_PROGRESS,
        current_index=0,
    )
    session.add(interview)
    await session.flush()
    await ensure_meet_room(session, interview)

    first = job.rubric[0]
    session.add_all(
        [
            Message(
                interview_id=interview.id,
                role="ai",
                content=interviewer.intro(job.title, resume),
                criterion=None,
                order=0,
            ),
            Message(
                interview_id=interview.id,
                role="ai",
                content=interviewer.question_for(first, resume),
                criterion=first["name"],
                order=1,
            ),
        ]
    )
    await session.commit()
    logger.info("interview.started id=%s job=%s", interview.id, job.id)
    return interview


async def submit_answer(
    session: AsyncSession,
    interview: Interview,
    job: Job,
    answer: str,
    interviewer: Interviewer | None = None,
    *,
    source: str = "chat",
    proctor_events: list[dict] | None = None,
) -> Interview:
    if interview.status != STATUS_IN_PROGRESS:
        raise InterviewError("Interview is already completed.")
    if not interview.consent_acknowledged:
        raise InterviewError("Candidate consent is required before answering.")

    interviewer = interviewer or get_interviewer()
    rubric = job.rubric
    idx = interview.current_index
    if idx >= len(rubric):  # pragma: no cover - guarded by status above
        raise InterviewError("No further questions for this interview.")

    append_proctor_events(interview, proctor_events)
    if source == MSG_SPEECH:
        increment_utterance(interview)

    current = rubric[idx]
    order = await _next_order(session, interview.id)
    session.add(
        Message(
            interview_id=interview.id,
            role="candidate",
            content=answer.strip(),
            criterion=current["name"],
            source=source,
            order=order,
        )
    )
    interview.current_index = idx + 1

    if interview.current_index < len(rubric):
        nxt = rubric[interview.current_index]
        candidate = await session.get(Candidate, interview.candidate_id)
        resume = candidate.resume_text if candidate else None
        session.add(
            Message(
                interview_id=interview.id,
                role="ai",
                content=interviewer.question_for(nxt, resume),
                criterion=nxt["name"],
                source=MSG_SPEECH if interview.video_session else "chat",
                order=order + 1,
            )
        )
        await session.commit()
        return interview

    await _finalize(session, interview, job, interviewer)
    await session.commit()
    logger.info(
        "interview.completed id=%s score=%s rec=%s",
        interview.id,
        interview.overall_score,
        interview.recommendation,
    )
    return interview


async def _finalize(
    session: AsyncSession, interview: Interview, job: Job, interviewer: Interviewer
) -> None:
    settings = get_settings()
    candidate = await session.get(Candidate, interview.candidate_id)
    resume = candidate.resume_text if candidate else None

    answers = list(
        await session.scalars(
            select(Message)
            .where(Message.interview_id == interview.id, Message.role == "candidate")
            .order_by(Message.order)
        )
    )
    # Answers are produced in rubric order; pair them up defensively by index.
    results: list[CriterionResult] = []
    answer_texts: list[str] = []
    for i, criterion in enumerate(job.rubric):
        answer_text = answers[i].content if i < len(answers) else ""
        answer_texts.append(answer_text)
        results.append(interviewer.score_answer(answer_text, criterion, resume))

    overall = aggregate(results)
    technical_score, soft_score = aggregate_by_skill(results)
    recommendation = decide(overall, job.threshold, settings.review_band)
    integrity = analyze_integrity(
        answer_texts,
        resume,
        job.rubric,
        proctor_events=proctor_events_from_session(interview),
    )

    interview.overall_score = overall
    interview.technical_score = technical_score
    interview.soft_score = soft_score
    interview.recommendation = recommendation
    interview.criteria_scores = [
        {
            "name": r.name,
            "weight": r.weight,
            "score": r.score,
            "reasoning": r.reasoning,
            "skill_type": r.skill_type,
        }
        for r in results
    ]
    interview.integrity_score = integrity["score"]
    interview.integrity_report = integrity
    interview.summary = interviewer.summarize(
        overall,
        recommendation,
        results,
        technical_score=technical_score,
        soft_score=soft_score,
        integrity_summary=integrity["summary"],
    )
    interview.status = STATUS_COMPLETED
    interview.completed_at = utcnow()

    if recommendation == REC_ADVANCE:
        candidate = await session.get(Candidate, interview.candidate_id)
        slot = await schedule_interview_for_org(
            session,
            interview.id,
            job.organization_id,
            title=f"Interview — {job.title}",
            attendee_email=candidate.email if candidate else "",
        )
        interview.scheduled_at = slot.scheduled_at
        interview.meeting_link = slot.meeting_link

    await audit.record(
        session,
        actor="system",
        action="interview.scored",
        interview_id=interview.id,
        detail={
            "overall_score": overall,
            "technical_score": technical_score,
            "soft_score": soft_score,
            "integrity_score": integrity["score"],
            "recommendation": recommendation,
        },
        commit=False,
    )


async def record_consent(session: AsyncSession, interview: Interview) -> Interview:
    """Record candidate consent. Required before answers are accepted."""
    if interview.consent_acknowledged:
        return interview
    interview.consent_acknowledged = True
    interview.consented_at = utcnow()
    await join_video_session(session, interview)
    await audit.record(
        session,
        actor="candidate",
        action="consent.acknowledged",
        interview_id=interview.id,
        commit=False,
    )
    await session.commit()
    return interview


async def record_decision(
    session: AsyncSession,
    interview: Interview,
    decision: str,
    actor_email: str,
    note: str | None = None,
) -> Interview:
    """Record a recruiter's final, human-in-the-loop decision."""
    if decision not in DECISIONS:
        raise InterviewError(f"Invalid decision '{decision}'.")
    if interview.status != STATUS_COMPLETED:
        raise InterviewError("Can only decide on a completed interview.")
    interview.final_decision = decision
    interview.decided_by = actor_email
    interview.decided_at = utcnow()
    await audit.record(
        session,
        actor=actor_email,
        action="decision.recorded",
        interview_id=interview.id,
        detail={"decision": decision, "note": note},
        commit=False,
    )
    await session.commit()
    logger.info("interview.decided id=%s decision=%s by=%s", interview.id, decision, actor_email)
    return interview
