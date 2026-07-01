"""Speech-to-text for candidate answers.

Tries Gemini audio understanding first, then falls back to OpenAI Whisper. This
matters when one provider is unavailable in the user's region (Gemini returns
"User location is not supported" in some countries).
"""

from __future__ import annotations

import logging

import httpx

from app.core.config import Settings
from app.services.gemini_client import extract_text, generate_from_audio

logger = logging.getLogger(__name__)

_TRANSCRIBE_PROMPT = (
    "Transcribe the spoken words in this audio clip exactly, in the original language. "
    "Return ONLY the transcribed text with no commentary, quotes, or labels. "
    "If there is no clear speech, return an empty string."
)


class TranscriptionUnavailable(Exception):
    """Raised when transcription cannot be performed."""


async def transcribe_audio(audio_bytes: bytes, mime_type: str, settings: Settings) -> str:
    if not audio_bytes:
        return ""

    errors: list[str] = []

    if settings.gemini_api_key:
        try:
            response = await generate_from_audio(
                settings,
                model=settings.gemini_model,
                prompt=_TRANSCRIBE_PROMPT,
                audio_bytes=audio_bytes,
                mime_type=_normalize_mime(mime_type),
            )
            text = extract_text(response).strip()
            if text:
                return text
        except Exception as exc:
            msg = str(exc)
            if "location is not supported" in msg.lower():
                errors.append("Gemini is not available in your region.")
            else:
                errors.append(f"Gemini transcription failed: {msg[:120]}")
            logger.warning("gemini transcription failed: %s", msg[:200])

    if settings.openai_api_key:
        try:
            return await _whisper_transcribe(audio_bytes, mime_type, settings)
        except Exception as exc:
            errors.append(f"OpenAI transcription failed: {str(exc)[:120]}")
            logger.warning("whisper transcription failed: %s", str(exc)[:200])

    if not settings.gemini_api_key and not settings.openai_api_key:
        raise TranscriptionUnavailable(
            "No transcription provider configured. Add a Gemini or OpenAI API key in Settings."
        )
    raise TranscriptionUnavailable(
        " ".join(errors) or "Transcription is currently unavailable."
    )


async def _whisper_transcribe(audio_bytes: bytes, mime_type: str, settings: Settings) -> str:
    ext = "wav" if "wav" in (mime_type or "") else "webm"
    async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
        res = await client.post(
            "https://api.openai.com/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            files={"file": (f"answer.{ext}", audio_bytes, mime_type or "audio/wav")},
            data={"model": "whisper-1"},
        )
    if res.status_code >= 400:
        raise RuntimeError(f"{res.status_code} {res.text[:160]}")
    return str(res.json().get("text", "")).strip()


def _normalize_mime(mime_type: str) -> str:
    base = (mime_type or "").split(";")[0].strip().lower()
    # Gemini accepts these audio types; map common browser outputs.
    supported = {
        "audio/wav",
        "audio/x-wav",
        "audio/mp3",
        "audio/mpeg",
        "audio/aac",
        "audio/ogg",
        "audio/flac",
        "audio/webm",
        "audio/aiff",
    }
    if base in supported:
        return "audio/wav" if base == "audio/x-wav" else base
    return "audio/webm"
