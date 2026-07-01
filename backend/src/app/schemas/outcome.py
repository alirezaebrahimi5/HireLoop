"""Hire outcome schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OutcomeIn(BaseModel):
    hired: bool
    performance_rating: float | None = Field(default=None, ge=0, le=100)
    retained_90d: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)


class OutcomeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_id: int
    hired: bool
    performance_rating: float | None = None
    retained_90d: bool | None = None
    notes: str | None = None
    recorded_by: str
    created_at: datetime
