"""Interview endpoints: answer loop, retrieval, report export."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import OrgContext, db_session, get_current_org, get_current_user
from app.core.config import get_settings
from app.models.candidate import Candidate
from app.models.compliance import (
    APPEAL_OPEN,
    AuditLog,
    CandidateDemographic,
)
from app.models.compliance import Appeal as AppealModel
from app.models.interview import STATUS_COMPLETED, Interview
from app.models.job import Job
from app.models.outcome import Outcome
from app.models.user import User
from app.schemas.compliance import (
    AppealIn,
    AppealOut,
    AuditEntryOut,
    ConsentIn,
    DecisionIn,
    DemographicsIn,
)
from app.schemas.interview import AnswerIn, AnswerResult, InterviewOut
from app.schemas.outcome import OutcomeIn, OutcomeOut
from app.schemas.passport import PassportIssued
from app.services import audit
from app.services.ats import get_ats_provider_for_org
from app.services.calendar_ics import build_ics
from app.services.interview_service import (
    InterviewError,
    record_consent,
    record_decision,
    submit_answer,
)
from app.services.passport_service import PassportError, issue_passport
from app.services.report import build_report, render_markdown

router = APIRouter(prefix="/interviews", tags=["interviews"])


async def _load_interview(session: AsyncSession, interview_id: int) -> Interview:
    interview = await session.scalar(
        select(Interview)
        .where(Interview.id == interview_id)
        .options(selectinload(Interview.messages))
    )
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    return interview


@router.get("/{interview_id}", response_model=InterviewOut)
async def get_interview(
    interview_id: int, session: AsyncSession = Depends(db_session)
) -> Interview:
    return await _load_interview(session, interview_id)


@router.post("/{interview_id}/consent", response_model=InterviewOut)
async def consent(
    interview_id: int,
    payload: ConsentIn,
    session: AsyncSession = Depends(db_session),
) -> Interview:
    interview = await _load_interview(session, interview_id)
    if not (payload.ai_disclosure_ack and payload.data_consent):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both AI disclosure and data consent are required to proceed.",
        )
    await record_consent(session, interview)
    return await _load_interview(session, interview_id)


@router.post("/{interview_id}/answer", response_model=AnswerResult)
async def answer(
    interview_id: int,
    payload: AnswerIn,
    session: AsyncSession = Depends(db_session),
) -> AnswerResult:
    interview = await _load_interview(session, interview_id)
    job = await session.get(Job, interview.job_id)
    if job is None:  # pragma: no cover - referential integrity
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    try:
        await submit_answer(
            session,
            interview,
            job,
            payload.answer,
            source=payload.source,
            proctor_events=payload.proctor_events,
        )
    except InterviewError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    interview = await _load_interview(session, interview_id)
    completed = interview.status == STATUS_COMPLETED

    next_question = None
    next_criterion = None
    if not completed and interview.messages:
        last = interview.messages[-1]
        if last.role == "ai":
            next_question = last.content
            next_criterion = last.criterion

    return AnswerResult(
        interview_id=interview.id,
        status=interview.status,
        completed=completed,
        next_question=next_question,
        next_criterion=next_criterion,
        result=InterviewOut.model_validate(interview) if completed else None,
    )


@router.get("/{interview_id}/report")
async def report(
    interview_id: int,
    fmt: str = Query("json", pattern="^(json|markdown)$", alias="format"),
    session: AsyncSession = Depends(db_session),
    _: User = Depends(get_current_user),
):
    interview = await _load_interview(session, interview_id)
    if interview.status != STATUS_COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report available only for completed interviews.",
        )
    job = await session.get(Job, interview.job_id)
    candidate = await session.get(Candidate, interview.candidate_id)
    data = build_report(job, candidate, interview)
    if fmt == "markdown":
        return PlainTextResponse(render_markdown(data), media_type="text/markdown")
    return data


@router.post("/{interview_id}/decision", response_model=InterviewOut)
async def decision(
    interview_id: int,
    payload: DecisionIn,
    session: AsyncSession = Depends(db_session),
    user: User = Depends(get_current_user),
) -> Interview:
    interview = await _load_interview(session, interview_id)
    try:
        await record_decision(session, interview, payload.decision, user.email, payload.note)
    except InterviewError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return await _load_interview(session, interview_id)


@router.post(
    "/{interview_id}/appeal",
    response_model=AppealOut,
    status_code=status.HTTP_201_CREATED,
)
async def submit_appeal(
    interview_id: int,
    payload: AppealIn,
    session: AsyncSession = Depends(db_session),
) -> AppealModel:
    await _load_interview(session, interview_id)
    appeal = AppealModel(interview_id=interview_id, reason=payload.reason, status=APPEAL_OPEN)
    session.add(appeal)
    await audit.record(
        session,
        actor="candidate",
        action="appeal.submitted",
        interview_id=interview_id,
        commit=False,
    )
    await session.commit()
    await session.refresh(appeal)
    return appeal


@router.post("/{interview_id}/demographics", status_code=status.HTTP_204_NO_CONTENT)
async def submit_demographics(
    interview_id: int,
    payload: DemographicsIn,
    session: AsyncSession = Depends(db_session),
) -> None:
    """Optional, consented self-report used ONLY for aggregate adverse-impact analysis."""
    await _load_interview(session, interview_id)
    if not payload.consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Consent is required to store demographic data.",
        )
    existing = await session.scalar(
        select(CandidateDemographic).where(CandidateDemographic.interview_id == interview_id)
    )
    if existing is None:
        session.add(
            CandidateDemographic(
                interview_id=interview_id, attributes=payload.attributes, consent=True
            )
        )
    else:
        existing.attributes = payload.attributes
        existing.consent = True
    await session.commit()


@router.get("/{interview_id}/audit", response_model=list[AuditEntryOut])
async def audit_trail(
    interview_id: int,
    session: AsyncSession = Depends(db_session),
    _: User = Depends(get_current_user),
) -> list[AuditLog]:
    await _load_interview(session, interview_id)
    return list(
        await session.scalars(
            select(AuditLog)
            .where(AuditLog.interview_id == interview_id)
            .order_by(AuditLog.created_at)
        )
    )


@router.post("/{interview_id}/outcome", response_model=OutcomeOut)
async def record_outcome(
    interview_id: int,
    payload: OutcomeIn,
    session: AsyncSession = Depends(db_session),
    user: User = Depends(get_current_user),
) -> Outcome:
    """Capture a hire outcome — the data that closes the validity loop."""
    interview = await _load_interview(session, interview_id)
    if interview.status != STATUS_COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Outcomes apply only to completed interviews.",
        )
    outcome = await session.scalar(
        select(Outcome).where(Outcome.interview_id == interview_id)
    )
    if outcome is None:
        outcome = Outcome(interview_id=interview_id, recorded_by=user.email)
        session.add(outcome)
    outcome.hired = payload.hired
    outcome.performance_rating = payload.performance_rating
    outcome.retained_90d = payload.retained_90d
    outcome.notes = payload.notes
    outcome.recorded_by = user.email
    await audit.record(
        session,
        actor=user.email,
        action="outcome.recorded",
        interview_id=interview_id,
        detail={"hired": payload.hired, "performance_rating": payload.performance_rating},
        commit=False,
    )
    await session.commit()
    await session.refresh(outcome)
    return outcome


@router.post(
    "/{interview_id}/passport",
    response_model=PassportIssued,
    status_code=status.HTTP_201_CREATED,
)
async def create_passport(
    interview_id: int,
    session: AsyncSession = Depends(db_session),
) -> PassportIssued:
    """Candidate issues a portable, verifiable passport from a completed interview."""
    interview = await _load_interview(session, interview_id)
    job = await session.get(Job, interview.job_id)
    candidate = await session.get(Candidate, interview.candidate_id)
    try:
        passport = await issue_passport(session, interview, job, candidate)
    except PassportError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    base = get_settings().public_base_url.rstrip("/")
    return PassportIssued.model_validate(
        {
            **passport.__dict__,
            "share_url": f"{base}/passport/{passport.token}",
        }
    )


@router.get("/{interview_id}/calendar.ics")
async def calendar_ics(
    interview_id: int,
    session: AsyncSession = Depends(db_session),
):
    interview = await _load_interview(session, interview_id)
    if interview.scheduled_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="No interview scheduled yet."
        )
    job = await session.get(Job, interview.job_id)
    candidate = await session.get(Candidate, interview.candidate_id)
    ics = build_ics(interview, job, candidate)
    return Response(
        content=ics,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="interview-{interview_id}.ics"'},
    )


@router.post("/{interview_id}/export-to-ats")
async def export_to_ats(
    interview_id: int,
    session: AsyncSession = Depends(db_session),
    user: User = Depends(get_current_user),
    org_ctx: OrgContext = Depends(get_current_org),
) -> dict:
    interview = await _load_interview(session, interview_id)
    candidate = await session.get(Candidate, interview.candidate_id)
    job = await session.get(Job, interview.job_id)
    if job is None or job.organization_id != org_ctx.organization.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    provider = await get_ats_provider_for_org(session, org_ctx.organization.id)
    result = await provider.push_candidate(
        {
            "job_title": job.title,
            "candidate_name": candidate.name,
            "candidate_email": candidate.email,
            "overall_score": interview.overall_score,
            "recommendation": interview.recommendation,
            "final_decision": interview.final_decision,
        }
    )
    await audit.record(
        session,
        actor=user.email,
        action="ats.export",
        interview_id=interview_id,
        detail=result,
    )
    return result
