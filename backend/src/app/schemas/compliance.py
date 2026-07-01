"""Compliance schemas: consent, decision, appeal, demographics, audit."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.interview import DECISIONS


class ConsentIn(BaseModel):
    ai_disclosure_ack: bool = Field(description="Candidate acknowledges this is an AI interview.")
    data_consent: bool = Field(description="Candidate consents to processing their answers.")


class DecisionIn(BaseModel):
    decision: str = Field(description="One of: advanced, rejected, on_hold.")
    note: str | None = Field(default=None, max_length=2000)

    @classmethod
    def _allowed(cls) -> set[str]:
        return DECISIONS


class AppealIn(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


class AppealResolveIn(BaseModel):
    resolution_note: str = Field(min_length=1, max_length=2000)


class AppealOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_id: int
    reason: str
    status: str
    resolution_note: str | None = None
    resolved_by: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class DemographicsIn(BaseModel):
    consent: bool = Field(description="Must be true to store; used only for aggregate analysis.")
    attributes: dict[str, str] = Field(
        default_factory=dict,
        description="Self-reported categories, e.g. {'gender': 'female'}.",
    )


class AuditEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_id: int | None
    actor: str
    action: str
    detail: dict | None = None
    created_at: datetime
