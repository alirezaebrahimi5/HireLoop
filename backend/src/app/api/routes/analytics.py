"""Org-wide analytics for recruiters."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import OrgContext, db_session, get_current_org
from app.schemas.analytics import AnalyticsOverview, RoiMetrics
from app.services.analytics import org_overview
from app.services.roi import roi_metrics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
async def analytics_overview(
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> AnalyticsOverview:
    data = await org_overview(session, org_ctx.organization.id)
    return AnalyticsOverview(**data)


@router.get("/roi", response_model=RoiMetrics)
async def analytics_roi(
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> RoiMetrics:
    data = await roi_metrics(session, org_ctx.organization.id)
    return RoiMetrics(**data)
