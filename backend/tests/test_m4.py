"""M4: orgs, billing limits, token revocation, integrations."""

from httpx import AsyncClient

VALID_JOB = {
    "title": "Customer Support Specialist",
    "description": "High-volume support role.",
    "vertical": "support",
    "threshold": 65,
    "rubric": [
        {
            "name": "Customer empathy",
            "weight": 3,
            "question": "Describe a time you turned around an upset customer.",
        },
    ],
}


async def test_register_creates_org(client: AsyncClient):
    org = await client.get("/api/org/me")
    assert org.status_code == 200
    body = org.json()
    assert body["name"]
    assert body["role"] == "owner"


async def test_billing_usage_on_free_plan(client: AsyncClient):
    usage = await client.get("/api/billing/usage")
    assert usage.status_code == 200
    body = usage.json()
    assert body["plan_code"] == "free"
    assert body["jobs_limit"] == 3


async def test_job_limit_on_free_plan(client: AsyncClient):
    for i in range(3):
        resp = await client.post("/api/jobs", json={**VALID_JOB, "title": f"Job {i}"})
        assert resp.status_code == 201
    blocked = await client.post("/api/jobs", json={**VALID_JOB, "title": "Job 4"})
    assert blocked.status_code == 402


async def test_upgrade_unlocks_more_jobs(client: AsyncClient):
    for i in range(3):
        await client.post("/api/jobs", json={**VALID_JOB, "title": f"Job {i}"})
    up = await client.post("/api/billing/upgrade", json={"plan_code": "pro"})
    assert up.status_code == 200
    assert up.json()["plan_code"] == "pro"
    extra = await client.post("/api/jobs", json={**VALID_JOB, "title": "Job after upgrade"})
    assert extra.status_code == 201


async def test_refresh_rotation_revokes_old_token(anon_client: AsyncClient):
    reg = (
        await anon_client.post(
            "/api/auth/register",
            json={"name": "Rot", "email": "rot@example.com", "password": "password123"},
        )
    ).json()
    old_refresh = reg["refresh_token"]
    new_tokens = await anon_client.post(
        "/api/auth/refresh", json={"refresh_token": old_refresh}
    )
    assert new_tokens.status_code == 200
    stale = await anon_client.post("/api/auth/refresh", json={"refresh_token": old_refresh})
    assert stale.status_code == 401


async def test_logout_revokes_refresh_token(client: AsyncClient, anon_client: AsyncClient):
    login = await anon_client.post(
        "/api/auth/login",
        json={"email": client.recruiter_email, "password": "password123"},  # type: ignore[attr-defined]
    )
    refresh = login.json()["refresh_token"]
    access = login.json()["access_token"]
    out = await anon_client.post(
        "/api/auth/logout",
        json={"refresh_token": refresh},
        headers={"Authorization": f"Bearer {access}"},
    )
    assert out.status_code == 204
    stale = await anon_client.post("/api/auth/refresh", json={"refresh_token": refresh})
    assert stale.status_code == 401


async def test_mock_connect_integration(client: AsyncClient):
    resp = await client.post("/api/integrations/greenhouse/mock-connect")
    assert resp.status_code == 200
    assert resp.json()["status"] == "connected"
    listed = await client.get("/api/integrations")
    gh = next(i for i in listed.json() if i["provider"] == "greenhouse")
    assert gh["status"] == "connected"


async def test_ats_export_uses_connected_integration(client: AsyncClient, anon_client: AsyncClient):
    await client.post("/api/integrations/greenhouse/mock-connect")
    job_id = (await client.post("/api/jobs", json=VALID_JOB)).json()["id"]
    itv = (
        await client.post(
            f"/api/jobs/{job_id}/interviews",
            json={"candidate_name": "Sam", "candidate_email": "sam@example.com"},
        )
    ).json()
    from tests.conftest import give_consent, strong_answer

    await give_consent(anon_client, itv["id"])
    await anon_client.post(
        f"/api/interviews/{itv['id']}/answer",
        json={"answer": strong_answer("customer empathy", "support", "planning")},
    )
    export = await client.post(f"/api/interviews/{itv['id']}/export-to-ats")
    assert export.status_code == 200
    assert export.json()["provider"] == "greenhouse"
