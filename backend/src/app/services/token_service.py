"""Issue, rotate, and revoke refresh tokens."""

from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    TOKEN_REFRESH,
    create_access_token,
    create_refresh_token,
    decode_token_payload,
)
from app.db.base import utcnow
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import TokenOut


class AuthTokenError(Exception):
    pass


async def issue_tokens(session: AsyncSession, user: User) -> TokenOut:
    access = create_access_token(user.email)
    refresh, jti = create_refresh_token(user.email)
    payload = decode_token_payload(refresh, TOKEN_REFRESH)
    if payload is None or payload.exp is None or jti is None:
        raise AuthTokenError("Failed to issue refresh token")
    session.add(
        RefreshToken(jti=jti, user_id=user.id, expires_at=payload.exp, revoked_at=None)
    )
    await session.commit()
    return TokenOut(access_token=access, refresh_token=refresh)


async def rotate_refresh(session: AsyncSession, refresh_token: str) -> TokenOut:
    payload = decode_token_payload(refresh_token, TOKEN_REFRESH)
    if payload is None or payload.jti is None:
        raise AuthTokenError("Invalid or expired refresh token")

    stored = await session.get(RefreshToken, payload.jti)
    if stored is None or stored.revoked_at is not None:
        raise AuthTokenError("Refresh token revoked or unknown")

    user = await session.scalar(select(User).where(User.email == payload.sub))
    if user is None:
        raise AuthTokenError("Unknown user")

    stored.revoked_at = utcnow()
    return await issue_tokens(session, user)


async def revoke_refresh_token(session: AsyncSession, refresh_token: str) -> None:
    payload = decode_token_payload(refresh_token, TOKEN_REFRESH)
    if payload is None or payload.jti is None:
        return
    stored = await session.get(RefreshToken, payload.jti)
    if stored and stored.revoked_at is None:
        stored.revoked_at = utcnow()
        await session.commit()


async def revoke_all_for_user(session: AsyncSession, user_id: int) -> int:
    result = await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    await session.commit()
    return result.rowcount or 0
