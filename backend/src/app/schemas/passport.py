"""Interview Passport schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.interview import CriterionScore


class PassportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token: str
    candidate_name: str
    candidate_email: str
    job_title: str
    overall_score: float
    recommendation: str | None = None
    criteria_scores: list[CriterionScore] | None = None
    issued_at: datetime


class PassportIssued(PassportOut):
    share_url: str


class PassportPublic(BaseModel):
    """Verification view — what an external employer sees."""

    model_config = ConfigDict(from_attributes=True)

    candidate_name: str
    job_title: str
    overall_score: float
    recommendation: str | None = None
    criteria_scores: list[CriterionScore] | None = None
    issued_at: datetime
    verified: bool = True
