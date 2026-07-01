"""Public Google Meet-style join endpoints (no auth required)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import db_session
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.job import Job
from app.schemas.meet import MeetLobbyOut
from app.services.video_session import meet_url_for, parse_interview_id, room_id_for

router = APIRouter(prefix="/meet", tags=["meet"])


async def _load_by_room(session: AsyncSession, room_id: str) -> tuple[Interview, Job, Candidate]:
    interview_id = parse_interview_id(room_id)
    if interview_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    row = await session.scalar(
        select(Interview)
        .where(Interview.id == interview_id)
        .options(selectinload(Interview.messages))
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    expected = room_id_for(row.id)
    stored = (row.video_session or {}).get("room_id")
    if stored and stored != room_id and room_id != expected:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    job = await session.get(Job, row.job_id)
    candidate = await session.get(Candidate, row.candidate_id)
    if job is None or candidate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")
    return row, job, candidate


@router.get("/{room_id}", response_model=MeetLobbyOut)
async def meet_lobby(room_id: str, session: AsyncSession = Depends(db_session)) -> MeetLobbyOut:
    """Resolve a shareable meet link to interview lobby metadata."""
    interview, job, candidate = await _load_by_room(session, room_id)
    url = (interview.video_session or {}).get("meeting_url") or meet_url_for(interview.id)
    return MeetLobbyOut(
        room_id=room_id_for(interview.id),
        interview_id=interview.id,
        job_title=job.title,
        candidate_name=candidate.name,
        status=interview.status,
        consent_acknowledged=interview.consent_acknowledged,
        meeting_url=url,
        join_path=f"/interviews/{interview.id}",
    )
