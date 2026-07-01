"""Interview, message, and scorecard schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class InterviewStart(BaseModel):
    candidate_name: str = Field(min_length=1, max_length=200)
    candidate_email: EmailStr
    resume_text: str | None = Field(default=None, max_length=20_000)
    autonomous: bool = True


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=10_000)
    source: str = Field(default="chat", pattern="^(chat|speech)$")
    proctor_events: list[dict[str, str]] | None = None


class ProctorEventIn(BaseModel):
    type: str = Field(min_length=1, max_length=80)
    detail: str = Field(default="", max_length=500)
    severity: str | None = Field(default=None, max_length=20)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str
    content: str
    criterion: str | None = None
    source: str = "chat"
    order: int


class VideoSessionOut(BaseModel):
    mode: str = "video"
    room_id: str
    meeting_url: str | None = None
    started_at: str | None = None
    screen_shared: bool = False
    screen_analysis_enabled: bool = True
    utterance_count: int = 0
    proctor_events: list[dict] = []
    agent: dict | None = None


class CriterionScore(BaseModel):
    name: str
    weight: float
    score: float
    reasoning: str
    skill_type: str | None = None


class IntegrityFlag(BaseModel):
    code: str
    severity: str
    message: str
    evidence: str


class IntegrityReport(BaseModel):
    score: float
    risk_level: str
    flags: list[IntegrityFlag]
    summary: str
    video_proctoring: bool = False


class InterviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    candidate_id: int
    status: str
    current_index: int
    overall_score: float | None = None
    technical_score: float | None = None
    soft_score: float | None = None
    recommendation: str | None = None
    summary: str | None = None
    criteria_scores: list[CriterionScore] | None = None
    integrity_score: float | None = None
    integrity_report: IntegrityReport | None = None
    video_session: VideoSessionOut | None = None
    scheduled_at: datetime | None = None
    meeting_link: str | None = None
    consent_acknowledged: bool = False
    consented_at: datetime | None = None
    final_decision: str | None = None
    decided_by: str | None = None
    decided_at: datetime | None = None
    created_at: datetime
    completed_at: datetime | None = None
    messages: list[MessageOut] = []


class AnswerResult(BaseModel):
    """Returned after each candidate answer."""

    interview_id: int
    status: str
    completed: bool
    next_question: str | None = None
    next_criterion: str | None = None
    # Present only when the interview just completed.
    result: InterviewOut | None = None


class CandidateRanking(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    interview_id: int
    candidate_id: int
    candidate_name: str
    candidate_email: str
    status: str
    overall_score: float | None = None
    technical_score: float | None = None
    soft_score: float | None = None
    integrity_score: float | None = None
    recommendation: str | None = None
    final_decision: str | None = None
    scheduled_at: datetime | None = None
