"""Interview Passport — a portable, verifiable screening result.

A candidate can issue a passport from a completed interview and reuse the verified
score across employers, with consent. This is the seed of the two-sided network.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


class Passport(Base):
    __tablename__ = "passports"

    id: Mapped[int] = mapped_column(primary_key=True)
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    candidate_email: Mapped[str] = mapped_column(String(320), index=True, nullable=False)
    candidate_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_interview_id: Mapped[int] = mapped_column(Integer, nullable=False)
    job_title: Mapped[str] = mapped_column(String(200), nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    recommendation: Mapped[str | None] = mapped_column(String(20), nullable=True)
    criteria_scores: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    consent: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
