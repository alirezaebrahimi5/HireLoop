"""Job posting with a weighted scoring rubric."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utcnow


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    vertical: Mapped[str] = mapped_column(String(100), default="general", nullable=False)

    # rubric: list of {"name": str, "weight": float, "question": str}
    rubric: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    threshold: Mapped[float] = mapped_column(Float, default=65.0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    interviews: Mapped[list[Interview]] = relationship(  # noqa: F821
        back_populates="job", cascade="all, delete-orphan"
    )
