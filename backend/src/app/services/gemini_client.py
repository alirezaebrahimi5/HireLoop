"""Gemini REST client via httpx.

Uses the Generative Language API directly so we avoid the `google-genai` native
wheel, which can crash with SIGILL inside Docker on Apple Silicon (arm64).
"""

from __future__ import annotations

import base64
import logging
from typing import Any

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


class GeminiApiError(Exception):
    """Gemini API request failed."""


async def generate_content(
    settings: Settings,
    *,
    model: str,
    prompt: str,
    response_modalities: list[str] | None = None,
    response_mime_type: str | None = None,
    speech_voice: str | None = None,
) -> dict[str, Any]:
    return await _post_generate(
        settings,
        model=model,
        prompt=prompt,
        response_modalities=response_modalities,
        response_mime_type=response_mime_type,
        speech_voice=speech_voice,
    )


def generate_content_sync(
    settings: Settings,
    *,
    model: str,
    prompt: str,
    response_mime_type: str | None = None,
) -> dict[str, Any]:
    return _post_generate_sync(
        settings,
        model=model,
        prompt=prompt,
        response_mime_type=response_mime_type,
    )


async def generate_from_audio(
    settings: Settings,
    *,
    model: str,
    prompt: str,
    audio_bytes: bytes,
    mime_type: str,
) -> dict[str, Any]:
    """Send an audio clip plus a text instruction (used for transcription)."""
    url = f"{GEMINI_API_BASE}/models/{model}:generateContent"
    headers = {"x-goog-api-key": settings.gemini_api_key or ""}
    body = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": mime_type,
                            "data": base64.b64encode(audio_bytes).decode("ascii"),
                        }
                    },
                ]
            }
        ]
    }
    async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
        res = await client.post(url, json=body, headers=headers)
        if res.status_code >= 400:
            logger.warning("gemini transcribe error: %s %s", res.status_code, res.text[:300])
            raise GeminiApiError(res.text[:300])
        return res.json()


def extract_text(response: dict[str, Any]) -> str:
    candidates = response.get("candidates") or []
    if not candidates:
        return ""
    parts = candidates[0].get("content", {}).get("parts") or []
    for part in parts:
        if "text" in part:
            return str(part["text"])
    return ""


def extract_inline_image(response: dict[str, Any]) -> tuple[bytes, str]:
    candidates = response.get("candidates") or []
    if not candidates:
        raise GeminiApiError("Gemini image returned no candidates")
    parts = candidates[0].get("content", {}).get("parts") or []
    for part in parts:
        inline = part.get("inlineData")
        if inline and inline.get("data"):
            raw = base64.b64decode(inline["data"])
            mime = inline.get("mimeType") or "image/png"
            return raw, mime.split(";")[0]
    raise GeminiApiError("Gemini image returned no inline data")


def extract_inline_audio(response: dict[str, Any]) -> tuple[bytes, str | None]:
    candidates = response.get("candidates") or []
    if not candidates:
        raise GeminiApiError("Gemini TTS returned no candidates")
    parts = candidates[0].get("content", {}).get("parts") or []
    for part in parts:
        inline = part.get("inlineData")
        if inline and inline.get("data"):
            pcm = base64.b64decode(inline["data"])
            return pcm, inline.get("mimeType")
    raise GeminiApiError("Gemini TTS returned no audio data")


def _build_body(
    prompt: str,
    *,
    response_modalities: list[str] | None = None,
    response_mime_type: str | None = None,
    speech_voice: str | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {"contents": [{"parts": [{"text": prompt}]}]}
    generation_config: dict[str, Any] = {}
    if response_modalities:
        generation_config["responseModalities"] = response_modalities
    if response_mime_type:
        generation_config["responseMimeType"] = response_mime_type
    if speech_voice:
        generation_config["speechConfig"] = {
            "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": speech_voice}}
        }
    if generation_config:
        body["generationConfig"] = generation_config
    return body


async def _post_generate(
    settings: Settings,
    *,
    model: str,
    prompt: str,
    response_modalities: list[str] | None = None,
    response_mime_type: str | None = None,
    speech_voice: str | None = None,
) -> dict[str, Any]:
    url = f"{GEMINI_API_BASE}/models/{model}:generateContent"
    headers = {"x-goog-api-key": settings.gemini_api_key or ""}
    body = _build_body(
        prompt,
        response_modalities=response_modalities,
        response_mime_type=response_mime_type,
        speech_voice=speech_voice,
    )
    async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
        res = await client.post(url, json=body, headers=headers)
        if res.status_code >= 400:
            logger.warning("gemini api error: %s %s", res.status_code, res.text[:300])
            raise GeminiApiError(res.text[:300])
        return res.json()


def _post_generate_sync(
    settings: Settings,
    *,
    model: str,
    prompt: str,
    response_mime_type: str | None = None,
) -> dict[str, Any]:
    url = f"{GEMINI_API_BASE}/models/{model}:generateContent"
    headers = {"x-goog-api-key": settings.gemini_api_key or ""}
    body = _build_body(prompt, response_mime_type=response_mime_type)
    with httpx.Client(timeout=settings.ai_timeout_seconds) as client:
        res = client.post(url, json=body, headers=headers)
        if res.status_code >= 400:
            logger.warning("gemini api error: %s %s", res.status_code, res.text[:300])
            raise GeminiApiError(res.text[:300])
        return res.json()
