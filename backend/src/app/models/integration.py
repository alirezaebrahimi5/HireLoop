"""OAuth integration credentials per organization."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow

PROVIDER_GOOGLE_CALENDAR = "google_calendar"
PROVIDER_MICROSOFT_CALENDAR = "microsoft_calendar"
PROVIDER_GREENHOUSE = "greenhouse"
PROVIDER_LEVER = "lever"

CALENDAR_PROVIDERS = {PROVIDER_GOOGLE_CALENDAR, PROVIDER_MICROSOFT_CALENDAR}
ATS_PROVIDERS = {PROVIDER_GREENHOUSE, PROVIDER_LEVER}
ALL_PROVIDERS = CALENDAR_PROVIDERS | ATS_PROVIDERS

STATUS_CONNECTED = "connected"
STATUS_DISCONNECTED = "disconnected"


class Integration(Base):
    __tablename__ = "integrations"
    __table_args__ = (UniqueConstraint("organization_id", "provider", name="uq_org_provider"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=STATUS_CONNECTED, nullable=False)

    access_token: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    refresh_token: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Provider-specific ids (account email, greenhouse site id, etc.)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)

    connected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
