"""Mock video-call session + proctor event tracking.

Production would integrate WebRTC (Daily/LiveKit) and real STT; this module keeps
the contract stable: join room, stream dialogue as chat, record screen/tab signals.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.base import utcnow
from app.models.interview import Interview

MSG_CHAT = "chat"
MSG_SPEECH = "speech"
MSG_SYSTEM = "system"

ROOM_PREFIX = "hireloop-room-"


def room_id_for(interview_id: int) -> str:
    return f"{ROOM_PREFIX}{interview_id}"


def parse_interview_id(room_id: str) -> int | None:
    if not room_id.startswith(ROOM_PREFIX):
        return None
    suffix = room_id[len(ROOM_PREFIX) :]
    if not suffix.isdigit():
        return None
    return int(suffix)


def meet_url_for(interview_id: int) -> str:
    base = get_settings().public_base_url.rstrip("/")
    return f"{base}/meet/{room_id_for(interview_id)}"


def pending_video_session(interview_id: int) -> dict[str, Any]:
    """Meet room created at interview start — candidate joins via shareable link."""
    return {
        "mode": "video",
        "room_id": room_id_for(interview_id),
        "meeting_url": meet_url_for(interview_id),
        "started_at": None,
        "joined_at": None,
        "screen_shared": False,
        "screen_analysis_enabled": True,
        "utterance_count": 0,
        "proctor_events": [],
    }


def new_video_session(interview_id: int) -> dict[str, Any]:
    now = utcnow().isoformat()
    session = pending_video_session(interview_id)
    session["started_at"] = now
    return session


from app.services.daily import create_daily_room


async def ensure_meet_room(session: AsyncSession, interview: Interview) -> Interview:
    """Attach meet link; provision Daily.co room when configured."""
    if interview.video_session and interview.video_session.get("meeting_url"):
        interview.meeting_link = interview.video_session["meeting_url"]
        return interview
    vs = pending_video_session(interview.id)
    daily = await create_daily_room(interview.id)
    if daily:
        vs.update(daily)
        vs["meeting_url"] = daily["daily_room_url"]
    interview.video_session = vs
    interview.meeting_link = vs["meeting_url"]
    return interview


async def join_video_session(session: AsyncSession, interview: Interview) -> Interview:
    vs = dict(interview.video_session or pending_video_session(interview.id))
    if not vs.get("started_at"):
        vs["started_at"] = utcnow().isoformat()
    vs["joined_at"] = utcnow().isoformat()
    interview.video_session = vs
    interview.meeting_link = vs["meeting_url"]
    return interview


def append_proctor_events(
    interview: Interview, events: list[dict[str, Any]] | None
) -> None:
    if not events:
        return
    vs = dict(interview.video_session or pending_video_session(interview.id))
    existing = list(vs.get("proctor_events") or [])
    for ev in events:
        entry = {"at": utcnow().isoformat(), **ev}
        existing.append(entry)
        if ev.get("type") == "screen_share_started":
            vs["screen_shared"] = True
    vs["proctor_events"] = existing
    interview.video_session = vs


def increment_utterance(interview: Interview) -> None:
    if not interview.video_session:
        return
    vs = dict(interview.video_session)
    vs["utterance_count"] = int(vs.get("utterance_count") or 0) + 1
    interview.video_session = vs


def proctor_events_from_session(interview: Interview) -> list[dict[str, Any]]:
    vs = interview.video_session or {}
    return list(vs.get("proctor_events") or [])
