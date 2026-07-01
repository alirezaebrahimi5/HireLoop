"""Recruiter authentication (access + refresh tokens, rate-limited)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session, get_current_user, rate_limit_auth
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginIn, RefreshIn, RegisterIn, TokenOut, UserOut
from app.schemas.org import LogoutIn
from app.services.org_service import create_org_for_user
from app.services.token_service import (
    AuthTokenError,
    issue_tokens,
    revoke_refresh_token,
    rotate_refresh,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=TokenOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth)],
)
async def register(payload: RegisterIn, session: AsyncSession = Depends(db_session)) -> TokenOut:
    existing = await session.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )
    user = User(
        name=payload.name,
        email=str(payload.email),
        hashed_password=hash_password(payload.password),
    )
    session.add(user)
    await session.flush()
    await create_org_for_user(session, user)
    return await issue_tokens(session, user)


@router.post("/login", response_model=TokenOut, dependencies=[Depends(rate_limit_auth)])
async def login(payload: LoginIn, session: AsyncSession = Depends(db_session)) -> TokenOut:
    user = await session.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password"
        )
    return await issue_tokens(session, user)


@router.post("/refresh", response_model=TokenOut)
async def refresh(payload: RefreshIn, session: AsyncSession = Depends(db_session)) -> TokenOut:
    try:
        return await rotate_refresh(session, payload.refresh_token)
    except AuthTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: LogoutIn,
    session: AsyncSession = Depends(db_session),
    _: User = Depends(get_current_user),
) -> None:
    if payload.refresh_token:
        await revoke_refresh_token(session, payload.refresh_token)


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)) -> User:
    return user
