"""Public meet link (Google Meet-style join) tests."""

from httpx import AsyncClient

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
    ],
}


async def test_interview_start_includes_meet_link(client: AsyncClient):
    job = (await client.post("/api/jobs", json=JOB)).json()
    interview = (
        await client.post(
            f"/api/jobs/{job['id']}/interviews",
            json={"candidate_name": "Sam", "candidate_email": "sam@example.com"},
        )
    ).json()
    assert interview["meeting_link"]
    assert "/meet/hireloop-room-" in interview["meeting_link"]
    assert interview["video_session"]
    assert interview["video_session"]["room_id"] == f"hireloop-room-{interview['id']}"
    assert interview["video_session"]["meeting_url"] == interview["meeting_link"]


async def test_public_meet_lobby(client: AsyncClient, anon_client: AsyncClient):
    job = (await client.post("/api/jobs", json=JOB)).json()
    interview = (
        await client.post(
            f"/api/jobs/{job['id']}/interviews",
            json={"candidate_name": "Jordan", "candidate_email": "j@example.com"},
        )
    ).json()
    room_id = interview["video_session"]["room_id"]
    resp = await anon_client.get(f"/api/meet/{room_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["interview_id"] == interview["id"]
    assert body["job_title"] == JOB["title"]
    assert body["candidate_name"] == "Jordan"
    assert body["join_path"] == f"/interviews/{interview['id']}"
    assert body["meeting_url"] == interview["meeting_link"]


async def test_meet_lobby_unknown_room(anon_client: AsyncClient):
    resp = await anon_client.get("/api/meet/hireloop-room-99999")
    assert resp.status_code == 404
