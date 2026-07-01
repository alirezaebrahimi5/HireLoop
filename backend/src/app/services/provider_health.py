"""Live connectivity tests for configured AI providers."""

from __future__ import annotations

import httpx

from app.core.config import Settings


def _quota(msg: str) -> bool:
    low = msg.lower()
    return "429" in msg or "quota" in low or "rate limit" in low


async def test_gemini_text(settings: Settings) -> tuple[bool, str]:
    if not settings.gemini_api_key:
        return False, "No Gemini API key set."
    try:
        from app.services.gemini_client import extract_text, generate_content

        res = await generate_content(
            settings,
            model=settings.gemini_model,
            prompt="Reply with the single word: ok",
        )
        text = extract_text(res).strip() or "(empty)"
        return True, f"{settings.gemini_model} responded: {text[:40]}"
    except Exception as exc:
        msg = str(exc)
        if _quota(msg):
            return False, "Reachable, but quota exceeded (429). Enable billing or wait for reset."
        return False, f"Error: {msg[:160]}"


async def test_gemini_tts(settings: Settings) -> tuple[bool, str]:
    if not settings.gemini_api_key:
        return False, "No Gemini API key set."
    try:
        from app.services.gemini_client import extract_inline_audio, generate_content

        res = await generate_content(
            settings,
            model=settings.gemini_tts_model,
            prompt="Say: hello",
            response_modalities=["AUDIO"],
            speech_voice=settings.gemini_tts_voice,
        )
        extract_inline_audio(res)
        return True, "Gemini voice synthesis works."
    except Exception as exc:
        msg = str(exc)
        if _quota(msg):
            return False, (
                "Quota exceeded (429). The free TTS tier is tiny — "
                "use D-ID/ElevenLabs or enable billing."
            )
        return False, f"Error: {msg[:160]}"


async def test_openai(settings: Settings) -> tuple[bool, str]:
    if not settings.openai_api_key:
        return False, "No OpenAI API key set."
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            res = await client.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            )
        if res.status_code == 401:
            return False, "Invalid OpenAI API key."
        if res.status_code >= 400:
            return False, f"OpenAI error {res.status_code}."
        return True, "OpenAI key is valid."
    except Exception as exc:
        return False, f"Error: {str(exc)[:160]}"


async def test_elevenlabs(settings: Settings) -> tuple[bool, str]:
    if not settings.elevenlabs_api_key:
        return False, "No ElevenLabs API key set."
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            res = await client.get(
                "https://api.elevenlabs.io/v1/user",
                headers={"xi-api-key": settings.elevenlabs_api_key},
            )
        if res.status_code == 401:
            return False, "Invalid ElevenLabs API key."
        if res.status_code >= 400:
            return False, f"ElevenLabs error {res.status_code}."
        return True, "ElevenLabs key is valid."
    except Exception as exc:
        return False, f"Error: {str(exc)[:160]}"


async def test_did(settings: Settings) -> tuple[bool, str]:
    if not settings.did_api_key:
        return False, "No D-ID API key set."
    try:
        from app.services.recruiter_lipsync import _did_auth

        auth = _did_auth(settings)
        async with httpx.AsyncClient(timeout=20.0) as client:
            res = await client.get("https://api.d-id.com/credits", auth=auth)
        if res.status_code in (401, 403):
            return False, (
                "Invalid D-ID key. Use the REST key as email:password from studio.d-id.com."
            )
        if res.status_code >= 400:
            return False, f"D-ID error {res.status_code}."
        data = res.json()
        credits = data.get("remaining")
        if credits is None and isinstance(data.get("credits"), list) and data["credits"]:
            credits = data["credits"][0].get("remaining")
        return True, f"D-ID key is valid. Credits remaining: {credits}."
    except Exception as exc:
        return False, f"Error: {str(exc)[:160]}"


PROVIDER_TESTS = {
    "gemini": test_gemini_text,
    "gemini_tts": test_gemini_tts,
    "openai": test_openai,
    "elevenlabs": test_elevenlabs,
    "did": test_did,
}
