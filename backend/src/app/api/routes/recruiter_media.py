"""Public recruiter avatar + voice endpoints for live interviews."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import Response

from app.core.config import Settings, get_settings
from app.schemas.recruiter_media import (
    DidRecruiterConfig,
    RecruiterConfigOut,
    RecruiterSpeakIn,
    TranscriptionOut,
)
from app.services.recruiter_lipsync import LipsyncVideoUnavailable, create_lipsync_video
from app.services.recruiter_portrait import get_recruiter_portrait
from app.services.recruiter_speech import RecruiterSpeechUnavailable, synthesize_recruiter_speech
from app.services.recruiter_transcribe import TranscriptionUnavailable, transcribe_audio

router = APIRouter(prefix="/recruiter-media", tags=["recruiter-media"])


def _app_settings() -> Settings:
    return get_settings()


def _uses_lipsync_avatar(settings: Settings) -> bool:
    # Lip-sync uses D-ID's built-in TTS, so it only needs a D-ID key (no Gemini).
    avatar = settings.recruiter_avatar.lower()
    if not settings.did_api_key:
        return False
    if avatar == "lipsync":
        return True
    return avatar == "auto"


def _uses_did_avatar(settings: Settings) -> bool:
    avatar = settings.recruiter_avatar.lower()
    has_did = bool(settings.did_agent_id and settings.did_client_key)
    if avatar == "did":
        return has_did
    return False


def _uses_gemini_avatar(settings: Settings) -> bool:
    avatar = settings.recruiter_avatar.lower()
    if not settings.gemini_api_key:
        return False
    if avatar == "gemini":
        return True
    if avatar == "auto" and not settings.did_api_key:
        return True
    return False


def _recruiter_mode(settings: Settings) -> str:
    if _uses_lipsync_avatar(settings):
        return "lipsync"
    if _uses_did_avatar(settings):
        return "did"
    if _uses_gemini_avatar(settings):
        return "gemini"
    if settings.recruiter_tts_provider == "elevenlabs" and settings.elevenlabs_api_key:
        return "elevenlabs"
    if settings.recruiter_tts_provider == "openai" and settings.openai_api_key:
        return "openai"
    if settings.recruiter_tts_provider == "auto":
        if settings.elevenlabs_api_key:
            return "elevenlabs"
        if settings.openai_api_key:
            return "openai"
    return "browser"


def _tts_available(settings: Settings) -> bool:
    if settings.gemini_api_key and settings.recruiter_tts_provider in {"auto", "gemini"}:
        return True
    if settings.elevenlabs_api_key and settings.recruiter_tts_provider in {"auto", "elevenlabs"}:
        return True
    if settings.openai_api_key and settings.recruiter_tts_provider in {"auto", "openai"}:
        return True
    return False


def _portrait_url(settings: Settings, mode: str) -> str:
    # Only use the Gemini-generated portrait endpoint for the photo ("gemini")
    # avatar. Lip-sync just needs a poster, so serve the static asset (no quota).
    if mode == "gemini" and settings.gemini_api_key:
        return f"{settings.api_base_url.rstrip('/')}/api/recruiter-media/portrait"
    return settings.recruiter_portrait_url


@router.get("/config", response_model=RecruiterConfigOut)
async def recruiter_config(settings: Settings = Depends(_app_settings)) -> RecruiterConfigOut:
    mode = _recruiter_mode(settings)
    did = None
    if mode == "did":
        did = DidRecruiterConfig(
            agent_id=settings.did_agent_id or "",
            client_key=settings.did_client_key or "",
        )
    return RecruiterConfigOut(
        name=settings.recruiter_name,
        mode=mode,
        portrait_url=_portrait_url(settings, mode),
        tts_available=_tts_available(settings),
        lipsync_available=_uses_lipsync_avatar(settings),
        did=did,
    )


@router.get("/portrait")
async def recruiter_portrait(settings: Settings = Depends(_app_settings)) -> Response:
    if not settings.gemini_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini not configured",
        )
    try:
        data, media_type = await get_recruiter_portrait(settings)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not load recruiter portrait.",
        ) from exc
    return Response(
        content=data,
        media_type=media_type,
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.post("/speak")
async def recruiter_speak(
    payload: RecruiterSpeakIn,
    settings: Settings = Depends(_app_settings),
) -> Response:
    try:
        audio, media_type, _provider = await synthesize_recruiter_speech(payload.text, settings)
    except RecruiterSpeechUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Recruiter voice synthesis failed.",
        ) from exc

    return Response(
        content=audio,
        media_type=media_type,
        headers={"Cache-Control": "no-store"},
    )


@router.post("/transcribe", response_model=TranscriptionOut)
async def recruiter_transcribe(
    audio: UploadFile = File(...),
    settings: Settings = Depends(_app_settings),
) -> TranscriptionOut:
    data = await audio.read()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty audio upload.")
    try:
        text = await transcribe_audio(data, audio.content_type or "audio/webm", settings)
    except TranscriptionUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Transcription failed.",
        ) from exc
    return TranscriptionOut(text=text)


@router.post("/speak-video")
async def recruiter_speak_video(
    payload: RecruiterSpeakIn,
    settings: Settings = Depends(_app_settings),
) -> Response:
    try:
        video = await create_lipsync_video(payload.text, settings)
    except LipsyncVideoUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RecruiterSpeechUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Lip-sync video generation failed.",
        ) from exc

    return Response(
        content=video,
        media_type="video/mp4",
        headers={"Cache-Control": "no-store"},
    )
