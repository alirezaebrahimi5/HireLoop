"""Generate and cache the Gemini recruiter portrait."""

from __future__ import annotations

import base64
import logging
from pathlib import Path

import httpx

from app.core.config import Settings
from app.services.gemini_client import GeminiApiError, extract_inline_image, generate_content

logger = logging.getLogger(__name__)

_BUNDLED_PORTRAIT = Path(__file__).resolve().parent.parent / "assets" / "jordan.jpg"

_PORTRAIT_PROMPT = (
    "Photorealistic professional video-call headshot of {name}, a warm friendly human recruiter. "
    "Business casual attire, soft natural office lighting, looking directly at the camera with a "
    "confident approachable smile, shoulders visible, clean neutral background, ultra realistic."
)

_cache: dict[str, tuple[bytes, str]] = {}


async def get_recruiter_portrait(settings: Settings) -> tuple[bytes, str]:
    """Return (image_bytes, media_type), cached per API key."""
    cache_key = settings.gemini_api_key or "static"
    if cache_key in _cache:
        return _cache[cache_key]

    if settings.gemini_api_key:
        try:
            image = await _generate_gemini_portrait(settings)
            _cache[cache_key] = image
            return image
        except Exception as exc:
            logger.warning("gemini portrait generation failed, using fallback: %s", exc)

    image = await _fallback_portrait(settings)
    _cache[cache_key] = image
    return image


async def _generate_gemini_portrait(settings: Settings) -> tuple[bytes, str]:
    prompt = _PORTRAIT_PROMPT.format(name=settings.recruiter_name)
    try:
        response = await generate_content(
            settings,
            model=settings.gemini_image_model,
            prompt=prompt,
            response_modalities=["IMAGE", "TEXT"],
        )
        return extract_inline_image(response)
    except GeminiApiError:
        return await _generate_imagen_portrait(settings, prompt)


async def _generate_imagen_portrait(settings: Settings, prompt: str) -> tuple[bytes, str]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_imagen_model}:predict"
    headers = {"x-goog-api-key": settings.gemini_api_key or ""}
    body = {
        "instances": [{"prompt": prompt}],
        "parameters": {"sampleCount": 1},
    }
    async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
        res = await client.post(url, json=body, headers=headers)
        if res.status_code >= 400:
            raise GeminiApiError(res.text[:300])
        data = res.json()
    predictions = data.get("predictions") or []
    if not predictions:
        raise GeminiApiError("Imagen returned no predictions")
    raw = predictions[0].get("bytesBase64Encoded")
    if not raw:
        raise GeminiApiError("Imagen returned no image bytes")
    mime = predictions[0].get("mimeType") or "image/png"
    return base64.b64decode(raw), mime


async def _fallback_portrait(settings: Settings) -> tuple[bytes, str]:
    if _BUNDLED_PORTRAIT.is_file():
        return _BUNDLED_PORTRAIT.read_bytes(), "image/jpeg"
    # Last resort: fetch the static asset served by the frontend.
    static_url = f"{settings.public_base_url.rstrip('/')}{settings.recruiter_portrait_url}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(static_url)
        res.raise_for_status()
        mime = res.headers.get("content-type") or "image/jpeg"
        return res.content, mime.split(";")[0]
