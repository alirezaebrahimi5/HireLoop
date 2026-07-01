"""D-ID Talks API — lip-synced recruiter video.

By default D-ID generates the voice itself from text (its built-in neural TTS),
which is fast (~10-15s) and needs no separate TTS provider or Gemini quota.
"""

from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)

DID_API_BASE = "https://api.d-id.com"
_BUNDLED_PORTRAIT = Path(__file__).resolve().parent.parent / "assets" / "jordan.jpg"

# Cached D-ID image URL per API key (upload the portrait once, reuse for talks).
_did_image_url_cache: dict[str, str] = {}


class LipsyncVideoUnavailable(Exception):
    """Raised when lip-sync video cannot be generated."""


def _did_auth(settings: Settings) -> tuple[str, str]:
    key = settings.did_api_key
    if not key:
        raise LipsyncVideoUnavailable(
            "D-ID API key not configured. Set HIRELOOP_DID_API_KEY (from studio.d-id.com account)."
        )
    if ":" in key:
        username, password = key.split(":", 1)
        return username, password
    return key, ""


def _valid_did_image_url(url: str) -> bool:
    lowered = url.lower().split("?")[0]
    return lowered.endswith((".jpg", ".jpeg", ".png")) or url.startswith("s3://")


async def create_lipsync_video(text: str, settings: Settings) -> bytes:
    """Text → D-ID lip-sync MP4 using D-ID's built-in neural voice."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Text is required")

    auth = _did_auth(settings)
    timeout = httpx.Timeout(settings.ai_timeout_seconds, connect=15.0)
    poll_timeout = max(settings.did_lipsync_timeout_seconds, 60.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        source_url = await _resolve_source_image_url(client, auth, settings)
        talk_id = await _create_talk(client, auth, source_url, cleaned, settings)
        result_url = await _poll_talk(client, auth, talk_id, poll_timeout)
        video_res = await client.get(result_url)
        if video_res.status_code >= 400:
            raise LipsyncVideoUnavailable("Could not download lip-sync video")
        return video_res.content


async def _resolve_source_image_url(
    client: httpx.AsyncClient,
    auth: tuple[str, str],
    settings: Settings,
) -> str:
    custom = (settings.did_source_url or "").strip()
    if custom and _valid_did_image_url(custom):
        return custom

    cache_key = settings.did_api_key or "default"
    if cache_key in _did_image_url_cache:
        return _did_image_url_cache[cache_key]

    if not _BUNDLED_PORTRAIT.is_file():
        raise LipsyncVideoUnavailable("Recruiter portrait asset is missing.")
    image_bytes = _BUNDLED_PORTRAIT.read_bytes()
    image_url = await _upload_image(client, auth, image_bytes, "portrait.jpg", "image/jpeg")
    _did_image_url_cache[cache_key] = image_url
    return image_url


async def _upload_image(
    client: httpx.AsyncClient,
    auth: tuple[str, str],
    image_bytes: bytes,
    filename: str,
    mime: str,
) -> str:
    res = await client.post(
        f"{DID_API_BASE}/images",
        auth=auth,
        files={"image": (filename, image_bytes, mime)},
        headers={"accept": "application/json"},
    )
    if res.status_code >= 400:
        logger.warning("d-id image upload failed: %s %s", res.status_code, res.text[:300])
        raise LipsyncVideoUnavailable("D-ID image upload failed")
    data = res.json()
    url = data.get("url")
    if not url:
        raise LipsyncVideoUnavailable("D-ID image upload returned no URL")
    return str(url)


async def _create_talk(
    client: httpx.AsyncClient,
    auth: tuple[str, str],
    source_url: str,
    text: str,
    settings: Settings,
) -> str:
    body = {
        "source_url": source_url,
        "script": {
            "type": "text",
            "input": text,
            "provider": {
                "type": settings.did_tts_provider,
                "voice_id": settings.did_tts_voice,
            },
        },
    }
    res = await client.post(
        f"{DID_API_BASE}/talks",
        auth=auth,
        json=body,
        headers={"accept": "application/json", "content-type": "application/json"},
    )
    if res.status_code >= 400:
        logger.warning("d-id talk create failed: %s %s", res.status_code, res.text[:300])
        raise LipsyncVideoUnavailable("D-ID talk creation failed")
    talk_id = res.json().get("id")
    if not talk_id:
        raise LipsyncVideoUnavailable("D-ID talk creation returned no id")
    return str(talk_id)


async def _poll_talk(
    client: httpx.AsyncClient,
    auth: tuple[str, str],
    talk_id: str,
    timeout_seconds: float,
) -> str:
    deadline = time.monotonic() + timeout_seconds
    url = f"{DID_API_BASE}/talks/{talk_id}"
    last_status = "unknown"

    while time.monotonic() < deadline:
        res = await client.get(url, auth=auth, headers={"accept": "application/json"})
        if res.status_code >= 400:
            raise LipsyncVideoUnavailable("D-ID talk status check failed")
        data: dict[str, Any] = res.json()
        last_status = str(data.get("status", ""))
        if last_status == "done":
            result = data.get("result_url")
            if not result:
                raise LipsyncVideoUnavailable("D-ID talk finished without video URL")
            return str(result)
        if last_status in {"error", "rejected"}:
            raise LipsyncVideoUnavailable(f"D-ID talk failed: {data.get('error', last_status)}")
        await asyncio.sleep(1.5)

    raise LipsyncVideoUnavailable(f"D-ID talk timed out (last status: {last_status})")
