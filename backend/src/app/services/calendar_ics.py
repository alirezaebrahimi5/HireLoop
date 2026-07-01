"""Build a standards-compliant iCalendar (.ics) invite for a scheduled interview."""

from __future__ import annotations

from datetime import datetime, timedelta

from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.job import Job


def _fmt(dt: datetime) -> str:
    return dt.astimezone().strftime("%Y%m%dT%H%M%SZ")


def build_ics(interview: Interview, job: Job, candidate: Candidate) -> str:
    start = interview.scheduled_at
    if start is None:
        raise ValueError("Interview is not scheduled.")
    end = start + timedelta(minutes=30)
    uid = f"hireloop-interview-{interview.id}@hireloop"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//HireLoop//Screening//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{_fmt(datetime.now())}",
        f"DTSTART:{_fmt(start)}",
        f"DTEND:{_fmt(end)}",
        f"SUMMARY:Interview — {job.title}",
        f"DESCRIPTION:Next-round interview for {candidate.name} ({job.title}).",
        f"LOCATION:{interview.meeting_link or 'TBD'}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"
