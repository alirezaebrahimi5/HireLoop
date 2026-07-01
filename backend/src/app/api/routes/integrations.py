"""OAuth integration connect/disconnect and mock dev connectors."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import OrgContext, db_session, get_current_org
from app.core.config import get_settings
from app.models.integration import ALL_PROVIDERS
from app.schemas.org import IntegrationOut
from app.services.integrations import (
    build_authorize_url,
    complete_oauth,
    disconnect,
    list_integrations,
    mock_connect,
    provider_configured,
)

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("", response_model=list[IntegrationOut])
async def get_integrations(
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> list[IntegrationOut]:
    rows = await list_integrations(session, org_ctx.organization.id)
    return [IntegrationOut(**row) for row in rows]


@router.get("/{provider}/authorize")
async def authorize_provider(
    provider: str,
    org_ctx: OrgContext = Depends(get_current_org),
) -> dict[str, str]:
    if provider not in ALL_PROVIDERS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown provider")
    if not provider_configured(provider):
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="OAuth credentials not configured. Use mock-connect in development.",
        )
    state = f"{org_ctx.organization.id}:{secrets.token_urlsafe(16)}"
    return {"authorize_url": build_authorize_url(provider, state)}


@router.get("/{provider}/callback")
async def oauth_callback(
    provider: str,
    code: str,
    state: str,
    session: AsyncSession = Depends(db_session),
) -> RedirectResponse:
    if provider not in ALL_PROVIDERS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown provider")
    try:
        org_id = int(state.split(":")[0])
    except (IndexError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid state") from exc
    await complete_oauth(session, org_id, provider, code)
    base = get_settings().public_base_url.rstrip("/")
    return RedirectResponse(url=f"{base}/integrations?connected={provider}")


@router.post("/{provider}/mock-connect", response_model=IntegrationOut)
async def connect_mock(
    provider: str,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> IntegrationOut:
    if provider not in ALL_PROVIDERS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown provider")
    integ = await mock_connect(session, org_ctx.organization.id, provider)
    return IntegrationOut(
        provider=integ.provider,
        status=integ.status,
        connected_at=integ.connected_at.isoformat(),
        oauth_available=provider_configured(provider),
    )


@router.delete("/{provider}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_provider(
    provider: str,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> None:
    if provider not in ALL_PROVIDERS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown provider")
    await disconnect(session, org_ctx.organization.id, provider)
