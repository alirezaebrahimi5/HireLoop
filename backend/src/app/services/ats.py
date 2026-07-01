"""ATS export — CSV, webhook, and OAuth-connected Greenhouse/Lever."""

from __future__ import annotations

import csv
import io
from typing import Any, Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.models.integration import PROVIDER_GREENHOUSE, PROVIDER_LEVER
from app.services.integrations import get_integration, push_to_ats_integration


def candidates_to_csv(rows: list[dict[str, Any]]) -> str:
    fields = [
        "candidate_name",
        "candidate_email",
        "status",
        "overall_score",
        "recommendation",
        "final_decision",
        "scheduled_at",
    ]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
    return buf.getvalue()


class ATSProvider(Protocol):
    name: str

    async def push_candidate(self, payload: dict[str, Any]) -> dict[str, Any]: ...


class NoopATSProvider:
    name = "noop"

    async def push_candidate(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {"status": "skipped", "provider": self.name}


class WebhookATSProvider:
    name = "webhook"

    def __init__(self, url: str) -> None:
        self.url = url

    async def push_candidate(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            import httpx

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(self.url, json=payload)
            return {"status": "sent", "provider": self.name, "http_status": resp.status_code}
        except Exception as exc:  # pragma: no cover
            return {"status": "error", "provider": self.name, "error": str(exc)}


class IntegrationATSProvider:
    def __init__(self, integration, push_fn):
        self.name = integration.provider
        self._integration = integration
        self._push_fn = push_fn

    async def push_candidate(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._push_fn(self._integration, payload)


def get_ats_provider(settings: Settings | None = None) -> ATSProvider:
    settings = settings or get_settings()
    if settings.ats_webhook_url:
        return WebhookATSProvider(settings.ats_webhook_url)
    return NoopATSProvider()


async def get_ats_provider_for_org(
    session: AsyncSession, org_id: int, settings: Settings | None = None
) -> ATSProvider:
    for provider in (PROVIDER_GREENHOUSE, PROVIDER_LEVER):
        integ = await get_integration(session, org_id, provider)
        if integ:
            return IntegrationATSProvider(integ, push_to_ats_integration)
    return get_ats_provider(settings)
