"""Public meet lobby schemas (Google Meet-style join links)."""

from __future__ import annotations

from pydantic import BaseModel


class MeetLobbyOut(BaseModel):
    room_id: str
    interview_id: int
    job_title: str
    candidate_name: str
    status: str
    consent_acknowledged: bool
    meeting_url: str
    join_path: str
