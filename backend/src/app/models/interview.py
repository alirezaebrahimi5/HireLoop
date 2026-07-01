"""Interview state machine + transcript messages."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utcnow

# Interview lifecycle.
STATUS_IN_PROGRESS = "in_progress"
STATUS_COMPLETED = "completed"

# Recommendations (AI suggestion).
REC_ADVANCE = "advance"
REC_REVIEW = "review"
REC_REJECT = "reject"

# Final human decisions.
DECISION_ADVANCED = "advanced"
DECISION_REJECTED = "rejected"
DECISION_ON_HOLD = "on_hold"
DECISIONS = {DECISION_ADVANCED, DECISION_REJECTED, DECISION_ON_HOLD}


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), index=True
    )

    status: Mapped[str] = mapped_column(String(20), default=STATUS_IN_PROGRESS, nullable=False)
    # Index of the next rubric criterion to ask about.
    current_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    technical_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    soft_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(String(20), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    # criteria_scores: list of {"name","weight","score","reasoning","skill_type"}
    criteria_scores: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    integrity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    # integrity_report: {"score","risk_level","flags","summary"}
    integrity_report: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    # video_session: room, proctor_events, screen analysis (mock video call)
    video_session: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    meeting_link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Consent gate (M2).
    consent_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Human-in-the-loop final decision (M2). The AI recommendation is only a suggestion.
    final_decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    decided_by: Mapped[str | None] = mapped_column(String(320), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    job: Mapped[Job] = relationship(back_populates="interviews")  # noqa: F821
    candidate: Mapped[Candidate] = relationship(back_populates="interviews")  # noqa: F821
    messages: Mapped[list[Message]] = relationship(
        back_populates="interview",
        cascade="all, delete-orphan",
        order_by="Message.order",
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    interview_id: Mapped[int] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # "ai" | "candidate"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # chat = typed; speech = mock STT from video call; system = proctor notices
    source: Mapped[str] = mapped_column(String(20), default="chat", nullable=False)
    # Which rubric criterion this message targets (questions and answers).
    criterion: Mapped[str | None] = mapped_column(String(200), nullable=True)
    order: Mapped[int] = mapped_column(Integer, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    interview: Mapped[Interview] = relationship(back_populates="messages")
