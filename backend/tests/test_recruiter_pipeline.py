"""Recruiter pipeline API tests."""

from httpx import AsyncClient

from app.services.demo_seed import DEMO_EMAIL, DEMO_PASSWORD, seed_demo


async def test_pipeline_summary_and_candidates(client: AsyncClient):
    await seed_demo(force=True)
    login = await client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    summary = await client.get("/api/recruiter/pipeline/summary", headers=headers)
    assert summary.status_code == 200
    body = summary.json()
    assert body["needs_decision"] > 0
    assert body["in_progress"] >= 12

    queue = await client.get(
        "/api/recruiter/pipeline/candidates?needs_action=true&page_size=5",
        headers=headers,
    )
    assert queue.status_code == 200
    page = queue.json()
    assert page["total"] > 0
    assert len(page["items"]) <= 5
    first = page["items"][0]
    assert "candidate_name" in first
    assert "job_title" in first
    assert "agent_status" in first
    assert page["summary"]["needs_decision"] == body["needs_decision"]


async def test_pipeline_search(client: AsyncClient):
    await seed_demo(force=True)
    login = await client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    resp = await client.get(
        "/api/recruiter/pipeline/candidates?q=Jordan",
        headers=headers,
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert any("Jordan" in i["candidate_name"] for i in items)
