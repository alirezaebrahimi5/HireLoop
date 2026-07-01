"""Daily.co room provisioning for production video interviews."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


async def create_daily_room(interview_id: int, settings: Settings | None = None) -> dict[str, Any] | None:
    """Create a Daily room when API key is configured; otherwise return None."""
    settings = settings or get_settings()
    if not settings.daily_api_key:
        return None

    room_name = f"hireloop-{interview_id}"
    payload: dict[str, Any] = {
        "name": room_name,
        "properties": {
            "enable_chat": True,
            "enable_screenshare": True,
            "start_video_off": False,
            "start_audio_off": False,
            "exp": int(__import__("time").time()) + 60 * 60 * 24,
        },
    }
    if settings.daily_domain:
        payload["domain"] = settings.daily_domain

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            "https://api.daily.co/v1/rooms",
            headers={
                "Authorization": f"Bearer {settings.daily_api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

    if resp.status_code >= 400:
        logger.warning("daily.create_failed id=%s %s", interview_id, resp.text)
        return None

    body = resp.json()
    url = body.get("url")
    return {
        "daily_room_name": room_name,
        "daily_room_url": url,
        "daily_token_required": False,
    }
