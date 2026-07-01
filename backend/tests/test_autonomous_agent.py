"""Autonomous AI hiring agent tests."""

import asyncio

from httpx import AsyncClient

from app.services.autonomous_agent import run_autonomous_pipeline
from app.services.notifications.email import clear_sent_emails, sent_emails

JOB = {
    "title": "Support Agent",
    "vertical": "support",
    "threshold": 65,
    "rubric": [
        {
            "name": "Empathy",
            "weight": 2,
            "skill_type": "soft",
            "question": "Tell us about a difficult customer.",
        },
        {
            "name": "Problem solving",
            "weight": 2,
            "skill_type": "technical",
            "question": "How do you debug an issue?",
        },
    ],
}


async def test_autonomous_agent_completes_interview(client: AsyncClient):
    clear_sent_emails()
    job = (await client.post("/api/jobs", json=JOB)).json()
    interview = (
        await client.post(
            f"/api/jobs/{job['id']}/interviews",
            json={
                "candidate_name": "Sam Auto",
                "candidate_email": "sam.auto@example.com",
                "autonomous": False,
            },
        )
    ).json()

    await run_autonomous_pipeline(
        interview["id"], recruiter_email=client.recruiter_email, auto_run=True
    )

    detail = (await client.get(f"/api/interviews/{interview['id']}")).json()
    assert detail["status"] == "completed"
    assert detail["overall_score"] is not None
    assert detail["video_session"]["agent"]["status"] == "completed"

    emails = sent_emails()
    assert any(e.to == "sam.auto@example.com" for e in emails)
    assert any(e.to == client.recruiter_email for e in emails)


async def test_autonomous_invite_only_when_auto_run_disabled(client: AsyncClient, monkeypatch):
    clear_sent_emails()
    monkeypatch.setenv("HIRELOOP_AUTONOMOUS_AUTO_RUN", "false")

    from app.core.config import get_settings

    get_settings.cache_clear()

    job = (await client.post("/api/jobs", json=JOB)).json()
    interview = (
        await client.post(
            f"/api/jobs/{job['id']}/interviews",
            json={
                "candidate_name": "Waiting",
                "candidate_email": "wait@example.com",
                "autonomous": False,
            },
        )
    ).json()

    await run_autonomous_pipeline(interview["id"], auto_run=False)

    detail = (await client.get(f"/api/interviews/{interview['id']}")).json()
    assert detail["status"] == "in_progress"
    assert detail["video_session"]["agent"]["status"] == "waiting_candidate"
    assert len(sent_emails()) == 1

    get_settings.cache_clear()


async def test_begin_interview_triggers_background_agent(client: AsyncClient, monkeypatch):
    monkeypatch.setenv("HIRELOOP_AUTONOMOUS_AGENT", "true")
    monkeypatch.setenv("HIRELOOP_AUTONOMOUS_AUTO_RUN", "true")
    from app.core.config import get_settings

    get_settings.cache_clear()

    clear_sent_emails()
    job = (await client.post("/api/jobs", json=JOB)).json()
    interview = (
        await client.post(
            f"/api/jobs/{job['id']}/interviews",
            json={
                "candidate_name": "Bg Task",
                "candidate_email": "bg@example.com",
                "autonomous": True,
            },
        )
    ).json()

    for _ in range(30):
        detail = (await client.get(f"/api/interviews/{interview['id']}")).json()
        if detail["status"] == "completed":
            break
        await asyncio.sleep(0.15)
    else:
        raise AssertionError("Background agent did not complete interview in time")

    assert sent_emails()

    get_settings.cache_clear()
