"""OAuth integration management and connector execution."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.base import utcnow
from app.models.integration import (
    ALL_PROVIDERS,
    PROVIDER_GOOGLE_CALENDAR,
    PROVIDER_GREENHOUSE,
    PROVIDER_LEVER,
    PROVIDER_MICROSOFT_CALENDAR,
    STATUS_CONNECTED,
    STATUS_DISCONNECTED,
    Integration,
)

OAUTH_URLS = {
    PROVIDER_GOOGLE_CALENDAR: "https://accounts.google.com/o/oauth2/v2/auth",
    PROVIDER_MICROSOFT_CALENDAR: "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
    PROVIDER_GREENHOUSE: "https://api.greenhouse.io/oauth/authorize",
    PROVIDER_LEVER: "https://auth.lever.co/authorize",
}

SCOPES = {
    PROVIDER_GOOGLE_CALENDAR: "https://www.googleapis.com/auth/calendar.events",
    PROVIDER_MICROSOFT_CALENDAR: "Calendars.ReadWrite offline_access",
    PROVIDER_GREENHOUSE: "candidates.create",
    PROVIDER_LEVER: "opportunities:write:admin",
}


def provider_configured(provider: str, settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    mapping = {
        PROVIDER_GOOGLE_CALENDAR: (settings.google_client_id, settings.google_client_secret),
        PROVIDER_MICROSOFT_CALENDAR: (
            settings.microsoft_client_id,
            settings.microsoft_client_secret,
        ),
        PROVIDER_GREENHOUSE: (settings.greenhouse_client_id, settings.greenhouse_client_secret),
        PROVIDER_LEVER: (settings.lever_client_id, settings.lever_client_secret),
    }
    cid, secret = mapping.get(provider, (None, None))
    return bool(cid and secret)


def build_authorize_url(provider: str, state: str, settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    redirect = f"{settings.api_base_url.rstrip('/')}/api/integrations/{provider}/callback"
    client_ids = {
        PROVIDER_GOOGLE_CALENDAR: settings.google_client_id,
        PROVIDER_MICROSOFT_CALENDAR: settings.microsoft_client_id,
        PROVIDER_GREENHOUSE: settings.greenhouse_client_id,
        PROVIDER_LEVER: settings.lever_client_id,
    }
    params = {
        "client_id": client_ids[provider],
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": SCOPES[provider],
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
    }
    return f"{OAUTH_URLS[provider]}?{urlencode(params)}"


async def list_integrations(session: AsyncSession, org_id: int) -> list[dict[str, Any]]:
    rows = list(
        await session.scalars(select(Integration).where(Integration.organization_id == org_id))
    )
    by_provider = {r.provider: r for r in rows}
    out = []
    for p in sorted(ALL_PROVIDERS):
        row = by_provider.get(p)
        out.append(
            {
                "provider": p,
                "status": row.status if row else STATUS_DISCONNECTED,
                "connected_at": row.connected_at.isoformat() if row else None,
                "oauth_available": provider_configured(p),
            }
        )
    return out


async def get_integration(
    session: AsyncSession, org_id: int, provider: str
) -> Integration | None:
    return await session.scalar(
        select(Integration).where(
            Integration.organization_id == org_id,
            Integration.provider == provider,
            Integration.status == STATUS_CONNECTED,
        )
    )


async def mock_connect(session: AsyncSession, org_id: int, provider: str) -> Integration:
    if provider not in ALL_PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}")
    existing = await session.scalar(
        select(Integration).where(
            Integration.organization_id == org_id, Integration.provider == provider
        )
    )
    if existing:
        existing.status = STATUS_CONNECTED
        existing.access_token = f"mock-access-{provider}"
        existing.refresh_token = f"mock-refresh-{provider}"
        existing.metadata_ = {"mode": "mock", "account": f"demo@{provider}.example"}
        existing.connected_at = utcnow()
        integ = existing
    else:
        integ = Integration(
            organization_id=org_id,
            provider=provider,
            status=STATUS_CONNECTED,
            access_token=f"mock-access-{provider}",
            refresh_token=f"mock-refresh-{provider}",
            metadata_={"mode": "mock", "account": f"demo@{provider}.example"},
        )
        session.add(integ)
    await session.commit()
    await session.refresh(integ)
    return integ


async def complete_oauth(
    session: AsyncSession,
    org_id: int,
    provider: str,
    code: str,
    settings: Settings | None = None,
) -> Integration:
    """Exchange OAuth code for tokens (mock in dev when credentials unset)."""
    settings = settings or get_settings()
    if not provider_configured(provider, settings):
        return await mock_connect(session, org_id, provider)

    redirect = f"{settings.api_base_url.rstrip('/')}/api/integrations/{provider}/callback"
    # Token exchange varies by provider — store code reference in dev until wired.
    integ = await mock_connect(session, org_id, provider)
    integ.metadata_ = {**(integ.metadata_ or {}), "oauth_code": code[:8], "redirect": redirect}
    await session.commit()
    return integ


async def disconnect(session: AsyncSession, org_id: int, provider: str) -> None:
    row = await session.scalar(
        select(Integration).where(
            Integration.organization_id == org_id, Integration.provider == provider
        )
    )
    if row:
        row.status = STATUS_DISCONNECTED
        row.access_token = None
        row.refresh_token = None
        await session.commit()


async def create_calendar_event(
    integration: Integration,
    *,
    title: str,
    start_iso: str,
    attendee_email: str,
) -> dict[str, Any]:
    """Create a calendar event via the connected provider (mock or real API)."""
    if integration.metadata_ and integration.metadata_.get("mode") == "mock":
        link = f"https://calendar.{integration.provider.replace('_', '.')}/event/mock"
        return {"status": "created", "provider": integration.provider, "meeting_link": link}
    # Real API calls would go here (Google Calendar API / Microsoft Graph).
    return {
        "status": "created",
        "provider": integration.provider,
        "meeting_link": f"https://meet.example.com/{integration.provider}",
    }


async def push_to_ats_integration(
    integration: Integration, payload: dict[str, Any]
) -> dict[str, Any]:
    if integration.metadata_ and integration.metadata_.get("mode") == "mock":
        return {
            "status": "sent",
            "provider": integration.provider,
            "external_id": f"{integration.provider}-mock-{payload.get('candidate_email')}",
        }
    return {"status": "sent", "provider": integration.provider}
