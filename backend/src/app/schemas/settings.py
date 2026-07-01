"""Schemas for runtime AI provider settings."""

from __future__ import annotations

from pydantic import BaseModel, Field


class KeyStatus(BaseModel):
    set: bool = False
    masked: str | None = None


class AiSettingsOut(BaseModel):
    ai_provider: str
    gemini_model: str
    openai_model: str
    elevenlabs_voice_id: str
    did_tts_voice: str
    recruiter_avatar: str
    recruiter_tts_provider: str
    gemini_api_key: KeyStatus
    openai_api_key: KeyStatus
    elevenlabs_api_key: KeyStatus
    did_api_key: KeyStatus


class AiSettingsIn(BaseModel):
    """All optional — blank/omitted fields are left unchanged."""

    ai_provider: str | None = None
    gemini_api_key: str | None = None
    gemini_model: str | None = None
    openai_api_key: str | None = None
    openai_model: str | None = None
    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str | None = None
    did_api_key: str | None = None
    did_tts_voice: str | None = None
    recruiter_avatar: str | None = None
    recruiter_tts_provider: str | None = None


class ProviderTestIn(BaseModel):
    provider: str = Field(..., description="gemini | gemini_tts | openai | elevenlabs | did")


class ProviderTestOut(BaseModel):
    provider: str
    ok: bool
    detail: str
