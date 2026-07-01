"""Recruiter command center — pipeline queue and action summary."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import OrgContext, PaginationParams, db_session, get_current_org, pagination_params
from app.schemas.pagination import paginate
from app.schemas.recruiter import PipelineCandidate, PipelineCandidatePage, PipelineSummary
from app.services.recruiter_pipeline import list_pipeline_candidates, pipeline_summary

router = APIRouter(prefix="/recruiter", tags=["recruiter"])


@router.get("/pipeline/summary", response_model=PipelineSummary)
async def get_pipeline_summary(
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> PipelineSummary:
    data = await pipeline_summary(session, org_ctx.organization.id)
    return PipelineSummary(**data)


@router.get("/pipeline/candidates", response_model=PipelineCandidatePage)
async def get_pipeline_candidates(
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
    pg: PaginationParams = Depends(pagination_params),
    job_id: int | None = None,
    status: str | None = Query(None, pattern="^(in_progress|completed)$"),
    recommendation: str | None = Query(None, pattern="^(advance|review|reject)$"),
    needs_action: bool = False,
    integrity_flagged: bool = False,
    q: str | None = Query(None, max_length=100),
) -> PipelineCandidatePage:
    items, total = await list_pipeline_candidates(
        session,
        org_ctx.organization.id,
        page=pg.page,
        page_size=pg.page_size,
        job_id=job_id,
        status=status,
        recommendation=recommendation,
        needs_action=needs_action,
        integrity_flagged=integrity_flagged,
        q=q,
    )
    summary = await pipeline_summary(session, org_ctx.organization.id)
    page = paginate(
        [PipelineCandidate(**row) for row in items],
        total=total,
        page=pg.page,
        page_size=pg.page_size,
    )
    return PipelineCandidatePage(**page.model_dump(), summary=PipelineSummary(**summary))
