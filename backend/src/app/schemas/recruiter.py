"""Recruiter pipeline API schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.schemas.pagination import PaginatedResponse


class PipelineSummary(BaseModel):
    in_progress: int
    needs_decision: int
    open_appeals: int
    integrity_review: int
    scheduled_this_week: int
    advance_ready: int


class PipelineCandidate(BaseModel):
    interview_id: int
    job_id: int
    job_title: str
    candidate_name: str
    candidate_email: str
    status: str
    recommendation: str | None
    overall_score: float | None
    technical_score: float | None
    soft_score: float | None
    integrity_score: float | None
    final_decision: str | None
    agent_status: str | None = None
    meeting_link: str | None = None
    scheduled_at: datetime | None = None
    created_at: datetime
    completed_at: datetime | None = None


class PipelineCandidatePage(PaginatedResponse[PipelineCandidate]):
    summary: PipelineSummary
