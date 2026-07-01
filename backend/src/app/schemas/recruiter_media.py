"""Recruiter avatar / voice configuration schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RecruiterSpeakIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=4096)


class TranscriptionOut(BaseModel):
    text: str = ""


class DidRecruiterConfig(BaseModel):
    agent_id: str
    client_key: str


class RecruiterConfigOut(BaseModel):
    name: str = "Jordan"
    mode: str = Field(description="did | lipsync | gemini | openai | elevenlabs | browser")
    portrait_url: str
    tts_available: bool
    lipsync_available: bool = False
    did: DidRecruiterConfig | None = None
