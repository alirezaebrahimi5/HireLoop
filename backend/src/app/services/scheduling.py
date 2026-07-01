"""Scheduling — mock fallback or real calendar via org integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integration import PROVIDER_GOOGLE_CALENDAR, PROVIDER_MICROSOFT_CALENDAR
from app.services.integrations import create_calendar_event, get_integration


@dataclass(frozen=True)
class ScheduledSlot:
    scheduled_at: datetime
    meeting_link: str
    provider: str = "internal"


def _next_business_day(start: datetime) -> datetime:
    day = start + timedelta(days=1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


from app.services.video_session import meet_url_for


def schedule_interview(interview_id: int, *, now: datetime | None = None) -> ScheduledSlot:
    now = now or datetime.now(UTC)
    day = _next_business_day(now)
    slot = datetime.combine(day.date(), time(10, 0), tzinfo=UTC)
    link = meet_url_for(interview_id)
    return ScheduledSlot(scheduled_at=slot, meeting_link=link, provider="internal")


async def schedule_interview_for_org(
    session: AsyncSession,
    interview_id: int,
    org_id: int,
    *,
    title: str = "Interview",
    attendee_email: str = "",
    now: datetime | None = None,
) -> ScheduledSlot:
    """Prefer connected calendar integration; fall back to internal mock slot."""
    for provider in (PROVIDER_GOOGLE_CALENDAR, PROVIDER_MICROSOFT_CALENDAR):
        integ = await get_integration(session, org_id, provider)
        if integ:
            base = schedule_interview(interview_id, now=now)
            result = await create_calendar_event(
                integ,
                title=title,
                start_iso=base.scheduled_at.isoformat(),
                attendee_email=attendee_email,
            )
            return ScheduledSlot(
                scheduled_at=base.scheduled_at,
                meeting_link=result.get("meeting_link", base.meeting_link),
                provider=integ.provider,
            )
    return schedule_interview(interview_id, now=now)
