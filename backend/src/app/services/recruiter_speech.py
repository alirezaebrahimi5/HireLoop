"""Realistic recruiter voice synthesis (Gemini / ElevenLabs / OpenAI)."""

from __future__ import annotations

import io
import logging
import wave
from typing import Literal

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)

TtsProvider = Literal["gemini", "openai", "elevenlabs"]


class RecruiterSpeechUnavailable(Exception):
    """Raised when no TTS provider is configured."""


async def synthesize_recruiter_speech(
    text: str,
    settings: Settings,
) -> tuple[bytes, str, TtsProvider]:
    """Return audio bytes, media type, and provider id."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Text is required")

    provider = settings.recruiter_tts_provider.lower()

    if provider == "elevenlabs" or (provider == "auto" and settings.elevenlabs_api_key):
        if settings.elevenlabs_api_key:
            audio = await _elevenlabs_tts(cleaned, settings)
            return audio, "audio/mpeg", "elevenlabs"

    if provider in {"gemini", "auto"} and settings.gemini_api_key:
        audio = await _gemini_tts(cleaned, settings)
        return audio, "audio/wav", "gemini"

    if provider in {"openai", "auto"} and settings.openai_api_key:
        audio = await _openai_tts(cleaned, settings)
        return audio, "audio/mpeg", "openai"

    if provider == "elevenlabs" and not settings.elevenlabs_api_key:
        raise RecruiterSpeechUnavailable("ElevenLabs API key is not configured")
    if provider == "gemini" and not settings.gemini_api_key:
        raise RecruiterSpeechUnavailable("Gemini API key is not configured")

    raise RecruiterSpeechUnavailable(
        "No TTS provider configured. Set HIRELOOP_GEMINI_API_KEY, "
        "HIRELOOP_OPENAI_API_KEY, or HIRELOOP_ELEVENLABS_API_KEY."
    )


def _pcm_to_wav(pcm: bytes, sample_rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return buf.getvalue()


def _parse_pcm_sample_rate(mime_type: str | None) -> int:
    if mime_type and "rate=" in mime_type:
        try:
            return int(mime_type.split("rate=")[1].split(";")[0])
        except ValueError:
            pass
    return 24000


async def _gemini_tts(text: str, settings: Settings) -> bytes:
    from app.services.gemini_client import extract_inline_audio, generate_content

    prompt = (
        f"{settings.recruiter_tts_instructions}\n\n"
        f"Read this interview question aloud in a natural, conversational way:\n{text}"
    )
    response = await generate_content(
        settings,
        model=settings.gemini_tts_model,
        prompt=prompt,
        response_modalities=["AUDIO"],
        speech_voice=settings.gemini_tts_voice,
    )
    pcm, mime_type = extract_inline_audio(response)
    rate = _parse_pcm_sample_rate(mime_type)
    return _pcm_to_wav(pcm, rate)


async def _openai_tts(text: str, settings: Settings) -> bytes:
    def _run() -> bytes:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key, timeout=settings.ai_timeout_seconds)
        response = client.audio.speech.create(
            model=settings.recruiter_tts_model,
            voice=settings.recruiter_tts_voice,
            input=text,
            instructions=settings.recruiter_tts_instructions,
            response_format="mp3",
            speed=settings.recruiter_tts_speed,
        )
        return response.content

    return await asyncio.to_thread(_run)


async def _elevenlabs_tts(text: str, settings: Settings) -> bytes:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{settings.elevenlabs_voice_id}"
    payload = {
        "text": text,
        "model_id": settings.elevenlabs_model,
        "voice_settings": {
            "stability": 0.45,
            "similarity_boost": 0.82,
            "style": 0.35,
            "use_speaker_boost": True,
        },
    }
    headers = {
        "xi-api-key": settings.elevenlabs_api_key or "",
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
        res = await client.post(url, json=payload, headers=headers)
        if res.status_code >= 400:
            logger.warning("elevenlabs tts failed: %s %s", res.status_code, res.text[:200])
            res.raise_for_status()
        return res.content
