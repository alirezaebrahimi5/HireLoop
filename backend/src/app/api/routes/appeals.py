"""Recruiter appeals administration."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session, get_current_user
from app.db.base import utcnow
from app.models.compliance import APPEAL_OPEN, APPEAL_RESOLVED, Appeal
from app.models.user import User
from app.schemas.compliance import AppealOut, AppealResolveIn
from app.services import audit

router = APIRouter(prefix="/appeals", tags=["appeals"])


@router.get("", response_model=list[AppealOut])
async def list_appeals(
    status_filter: str | None = Query(default=None, alias="status"),
    session: AsyncSession = Depends(db_session),
    _: User = Depends(get_current_user),
) -> list[Appeal]:
    stmt = select(Appeal).order_by(Appeal.created_at.desc())
    if status_filter in {APPEAL_OPEN, APPEAL_RESOLVED}:
        stmt = stmt.where(Appeal.status == status_filter)
    return list(await session.scalars(stmt))


@router.post("/{appeal_id}/resolve", response_model=AppealOut)
async def resolve_appeal(
    appeal_id: int,
    payload: AppealResolveIn,
    session: AsyncSession = Depends(db_session),
    user: User = Depends(get_current_user),
) -> Appeal:
    appeal = await session.get(Appeal, appeal_id)
    if appeal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appeal not found")
    appeal.status = APPEAL_RESOLVED
    appeal.resolution_note = payload.resolution_note
    appeal.resolved_by = user.email
    appeal.resolved_at = utcnow()
    await audit.record(
        session,
        actor=user.email,
        action="appeal.resolved",
        interview_id=appeal.interview_id,
        detail={"appeal_id": appeal.id},
        commit=False,
    )
    await session.commit()
    await session.refresh(appeal)
    return appeal
