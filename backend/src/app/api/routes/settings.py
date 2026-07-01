"""Runtime AI provider settings — view, update, and test API keys."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.core.config import Settings, get_settings
from app.models.user import User
from app.schemas.settings import (
    AiSettingsIn,
    AiSettingsOut,
    KeyStatus,
    ProviderTestIn,
    ProviderTestOut,
)
from app.services.provider_health import PROVIDER_TESTS
from app.services.runtime_config import save_overrides

router = APIRouter(prefix="/settings", tags=["settings"])


def _mask(value: str | None) -> KeyStatus:
    if not value:
        return KeyStatus(set=False, masked=None)
    tail = value[-4:] if len(value) >= 4 else value
    return KeyStatus(set=True, masked=f"••••{tail}")


def _build(settings: Settings) -> AiSettingsOut:
    return AiSettingsOut(
        ai_provider=settings.ai_provider,
        gemini_model=settings.gemini_model,
        openai_model=settings.openai_model,
        elevenlabs_voice_id=settings.elevenlabs_voice_id,
        did_tts_voice=settings.did_tts_voice,
        recruiter_avatar=settings.recruiter_avatar,
        recruiter_tts_provider=settings.recruiter_tts_provider,
        gemini_api_key=_mask(settings.gemini_api_key),
        openai_api_key=_mask(settings.openai_api_key),
        elevenlabs_api_key=_mask(settings.elevenlabs_api_key),
        did_api_key=_mask(settings.did_api_key),
    )


@router.get("/ai", response_model=AiSettingsOut)
async def get_ai_settings(_user: User = Depends(get_current_user)) -> AiSettingsOut:
    return _build(get_settings())


@router.put("/ai", response_model=AiSettingsOut)
async def update_ai_settings(
    payload: AiSettingsIn,
    _user: User = Depends(get_current_user),
) -> AiSettingsOut:
    save_overrides(payload.model_dump(exclude_unset=True))
    return _build(get_settings())


@router.post("/ai/test", response_model=ProviderTestOut)
async def test_ai_provider(
    payload: ProviderTestIn,
    _user: User = Depends(get_current_user),
) -> ProviderTestOut:
    fn = PROVIDER_TESTS.get(payload.provider)
    if fn is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown provider '{payload.provider}'.",
        )
    ok, detail = await fn(get_settings())
    return ProviderTestOut(provider=payload.provider, ok=ok, detail=detail)
