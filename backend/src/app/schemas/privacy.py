"""GDPR-style privacy schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class CandidateEraseIn(BaseModel):
    email: EmailStr


class CandidateEraseOut(BaseModel):
    deleted: int
    email: str


class PrivacyExportOut(BaseModel):
    organization_id: int
    jobs: list[dict]
    interviews: list[dict]
