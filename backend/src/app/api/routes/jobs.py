"""Job + rubric endpoints, plus starting interviews and ranked candidates."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.job import Job
from app.models.user import User
from app.api.deps import (
    OrgContext,
    PaginationParams,
    db_session,
    get_current_org,
    get_current_user,
    pagination_params,
)
from app.schemas.interview import CandidateRanking, InterviewOut, InterviewStart
from app.schemas.job import JobCreate, JobOut, JobSummary, JobTemplateSummary
from app.schemas.pagination import PaginatedResponse, paginate
from app.services.adverse_impact import analyze_job
from app.services.ats import candidates_to_csv
from app.services.billing.limits import (
    PlanLimitError,
    check_can_create_job,
    check_can_start_interview,
)
from app.core.config import get_settings
from app.services.autonomous_agent import run_autonomous_pipeline
from app.services.interview_service import start_interview
from app.services.job_templates import get_template, list_templates
from app.services.validity import analyze_job_validity

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobListPage(PaginatedResponse[JobSummary]):
    """Paginated jobs plus org-wide candidate count for dashboard stats."""

    total_candidates: int = 0


async def _get_job(session: AsyncSession, job_id: int, org_id: int) -> Job:
    job = await session.get(Job, job_id)
    if job is None or job.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return job


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: JobCreate,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> Job:
    try:
        await check_can_create_job(session, org_ctx.organization.id)
    except PlanLimitError as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc
    job = Job(
        organization_id=org_ctx.organization.id,
        title=payload.title,
        description=payload.description,
        vertical=payload.vertical,
        rubric=[c.model_dump() for c in payload.rubric],
        threshold=payload.threshold,
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


@router.get("/templates", response_model=list[JobTemplateSummary])
async def job_templates() -> list[JobTemplateSummary]:
    return [JobTemplateSummary(**t) for t in list_templates()]


@router.post("/from-template/{template_id}", response_model=JobOut, status_code=status.HTTP_201_CREATED)
async def create_job_from_template(
    template_id: str,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> Job:
    template = get_template(template_id)
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    try:
        await check_can_create_job(session, org_ctx.organization.id)
    except PlanLimitError as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc
    job = Job(
        organization_id=org_ctx.organization.id,
        title=template["title"],
        description=template["description"],
        vertical=template["vertical"],
        rubric=template["rubric"],
        threshold=template["threshold"],
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


@router.get("", response_model=JobListPage)
async def list_jobs(
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
    pg: PaginationParams = Depends(pagination_params),
) -> JobListPage:
    org_id = org_ctx.organization.id
    org_filter = Job.organization_id == org_id
    total = await session.scalar(select(func.count()).select_from(Job).where(org_filter)) or 0
    total_candidates = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .join(Job, Interview.job_id == Job.id)
        .where(Job.organization_id == org_id)
    ) or 0

    count_subq = (
        select(Interview.job_id, func.count(Interview.id).label("cnt"))
        .group_by(Interview.job_id)
        .subquery()
    )
    rows = await session.execute(
        select(Job, func.coalesce(count_subq.c.cnt, 0))
        .outerjoin(count_subq, Job.id == count_subq.c.job_id)
        .where(org_filter)
        .order_by(Job.created_at.desc())
        .offset(pg.offset)
        .limit(pg.page_size)
    )
    items = [
        JobSummary(
            id=job.id,
            title=job.title,
            vertical=job.vertical,
            threshold=job.threshold,
            created_at=job.created_at,
            candidate_count=cnt,
        )
        for job, cnt in rows.all()
    ]
    page = paginate(items, total=total, page=pg.page, page_size=pg.page_size)
    return JobListPage(**page.model_dump(), total_candidates=total_candidates)


@router.get("/{job_id}", response_model=JobOut)
async def get_job(
    job_id: int,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> Job:
    return await _get_job(session, job_id, org_ctx.organization.id)


@router.get("/{job_id}/candidates", response_model=PaginatedResponse[CandidateRanking])
async def ranked_candidates(
    job_id: int,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
    pg: PaginationParams = Depends(pagination_params),
) -> PaginatedResponse[CandidateRanking]:
    await _get_job(session, job_id, org_ctx.organization.id)
    base = (
        select(Interview, Candidate)
        .join(Candidate, Interview.candidate_id == Candidate.id)
        .where(Interview.job_id == job_id)
    )
    total = await session.scalar(
        select(func.count()).select_from(Interview).where(Interview.job_id == job_id)
    ) or 0
    rows = await session.execute(
        base.order_by(
            Interview.overall_score.is_(None),
            Interview.overall_score.desc(),
            Interview.created_at.desc(),
        )
        .offset(pg.offset)
        .limit(pg.page_size)
    )
    items = [
        CandidateRanking(
            interview_id=itv.id,
            candidate_id=cand.id,
            candidate_name=cand.name,
            candidate_email=cand.email,
            status=itv.status,
            overall_score=itv.overall_score,
            technical_score=itv.technical_score,
            soft_score=itv.soft_score,
            integrity_score=itv.integrity_score,
            recommendation=itv.recommendation,
            final_decision=itv.final_decision,
            scheduled_at=itv.scheduled_at,
        )
        for itv, cand in rows.all()
    ]
    return paginate(items, total=total, page=pg.page, page_size=pg.page_size)


@router.get("/{job_id}/adverse-impact")
async def adverse_impact(
    job_id: int,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> dict:
    await _get_job(session, job_id, org_ctx.organization.id)
    return await analyze_job(session, job_id)


@router.get("/{job_id}/validity")
async def validity(
    job_id: int,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> dict:
    await _get_job(session, job_id, org_ctx.organization.id)
    return await analyze_job_validity(session, job_id)


@router.get("/{job_id}/export")
async def export_candidates(
    job_id: int,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
):
    await _get_job(session, job_id, org_ctx.organization.id)
    rows = await session.execute(
        select(Interview, Candidate)
        .join(Candidate, Interview.candidate_id == Candidate.id)
        .where(Interview.job_id == job_id)
        .order_by(Interview.overall_score.desc())
    )
    data = [
        {
            "candidate_name": cand.name,
            "candidate_email": cand.email,
            "status": itv.status,
            "overall_score": itv.overall_score,
            "recommendation": itv.recommendation,
            "final_decision": itv.final_decision,
            "scheduled_at": itv.scheduled_at.isoformat() if itv.scheduled_at else "",
        }
        for itv, cand in rows.all()
    ]
    csv_text = candidates_to_csv(data)
    return PlainTextResponse(
        csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="job-{job_id}-candidates.csv"'},
    )


@router.post(
    "/{job_id}/interviews",
    response_model=InterviewOut,
    status_code=status.HTTP_201_CREATED,
)
async def begin_interview(
    job_id: int,
    payload: InterviewStart,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
    user: User = Depends(get_current_user),
) -> Interview:
    job = await _get_job(session, job_id, org_ctx.organization.id)
    try:
        await check_can_start_interview(session, org_ctx.organization.id)
    except PlanLimitError as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc
    interview = await start_interview(
        session,
        job,
        payload.candidate_name,
        str(payload.candidate_email),
        payload.resume_text,
    )
    result = await session.scalar(
        select(Interview)
        .where(Interview.id == interview.id)
        .options(selectinload(Interview.messages))
    )
    settings = get_settings()
    if settings.autonomous_agent_enabled and payload.autonomous and result is not None:
        background_tasks.add_task(
            run_autonomous_pipeline,
            result.id,
            recruiter_email=user.email,
        )
    return result
