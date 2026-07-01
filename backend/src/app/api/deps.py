"""Shared API dependencies."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import ratelimit
from app.core.config import get_settings
from app.core.security import TOKEN_ACCESS, decode_token
from app.db.base import get_session
from app.models.organization import Organization, OrganizationMember
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class OrgContext:
    organization: Organization
    membership: OrganizationMember


@dataclass(frozen=True)
class PaginationParams:
    page: int
    page_size: int
    offset: int


def pagination_params(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100, alias="page_size"),
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size, offset=(page - 1) * page_size)


async def rate_limit_auth(request: Request) -> None:
    """Throttle auth endpoints per client IP to blunt brute-force attempts."""
    settings = get_settings()
    client = request.client.host if request.client else "unknown"
    key = f"auth:{client}:{request.url.path}"
    allowed = await ratelimit.hit(key, settings.auth_rate_limit, settings.auth_rate_window_seconds)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Please wait and try again.",
        )


async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_session():
        yield session


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(db_session),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    email = decode_token(credentials.credentials, expected_type=TOKEN_ACCESS)
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = await session.scalar(select(User).where(User.email == email))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown user")
    return user


async def get_current_org(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> OrgContext:
    row = await session.execute(
        select(OrganizationMember, Organization)
        .join(Organization, OrganizationMember.organization_id == Organization.id)
        .where(OrganizationMember.user_id == user.id)
        .order_by(OrganizationMember.created_at)
        .limit(1)
    )
    result = row.first()
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No organization membership found.",
        )
    membership, organization = result
    return OrgContext(organization=organization, membership=membership)
