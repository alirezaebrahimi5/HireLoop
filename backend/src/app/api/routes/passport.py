"""Public Interview Passport verification."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.models.passport import Passport
from app.schemas.passport import PassportPublic

router = APIRouter(prefix="/passport", tags=["passport"])


@router.get("/{token}", response_model=PassportPublic)
async def verify_passport(
    token: str, session: AsyncSession = Depends(db_session)
) -> Passport:
    passport = await session.scalar(select(Passport).where(Passport.token == token))
    if passport is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Passport not found")
    return passport
