"""GDPR-style data export and candidate erasure."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import OrgContext, db_session, get_current_org
from app.schemas.privacy import CandidateEraseIn, CandidateEraseOut, PrivacyExportOut
from app.services.privacy import erase_candidate_by_email, export_org_data

router = APIRouter(prefix="/privacy", tags=["privacy"])


@router.get("/export", response_model=PrivacyExportOut)
async def export_data(
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> JSONResponse:
    data = await export_org_data(session, org_ctx.organization.id)
    return JSONResponse(content=data)


@router.post("/erase", response_model=CandidateEraseOut)
async def erase_candidate(
    payload: CandidateEraseIn,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> CandidateEraseOut:
    result = await erase_candidate_by_email(session, org_ctx.organization.id, payload.email)
    return CandidateEraseOut(**result)
