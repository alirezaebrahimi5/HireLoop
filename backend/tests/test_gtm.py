"""GTM features: Stripe checkout, templates, ROI, privacy, OAuth callback."""

import json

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


async def test_list_job_templates(client: AsyncClient):
    resp = await client.get("/api/jobs/templates")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) >= 4
    assert body[0]["id"]
    assert body[0]["criteria_count"] >= 1


async def test_create_job_from_template(client: AsyncClient):
    templates = (await client.get("/api/jobs/templates")).json()
    tid = templates[0]["id"]
    resp = await client.post(f"/api/jobs/from-template/{tid}")
    assert resp.status_code == 201
    body = resp.json()
    assert body["title"]
    assert len(body["rubric"]) >= 1


async def test_create_from_unknown_template_404(client: AsyncClient):
    resp = await client.post("/api/jobs/from-template/does-not-exist")
    assert resp.status_code == 404


async def test_mock_stripe_checkout(client: AsyncClient):
    resp = await client.post("/api/billing/checkout", json={"plan_code": "pro"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "mock"
    assert "checkout_url" in body
    usage = await client.get("/api/billing/usage")
    assert usage.json()["plan_code"] == "pro"


async def test_stripe_webhook_checkout_completed(client: AsyncClient):
    org = (await client.get("/api/org/me")).json()
    org_id = org["id"]
    event = {
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "metadata": {"org_id": str(org_id), "plan_code": "enterprise"},
                "client_reference_id": str(org_id),
                "subscription": "sub_test_123",
            }
        },
    }
    resp = await client.post(
        "/api/billing/webhook",
        content=json.dumps(event),
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 200
    usage = await client.get("/api/billing/usage")
    assert usage.json()["plan_code"] == "enterprise"


async def test_analytics_roi(client: AsyncClient):
    resp = await client.get("/api/analytics/roi")
    assert resp.status_code == 200
    body = resp.json()
    assert "headline" in body
    assert "estimated_hours_saved" in body
    assert body["minutes_per_manual_screen"] == 45


async def test_privacy_export(client: AsyncClient):
    resp = await client.get("/api/privacy/export")
    assert resp.status_code == 200
    body = resp.json()
    assert "organization_id" in body
    assert "interviews" in body


async def test_privacy_erase_no_match(client: AsyncClient):
    resp = await client.post(
        "/api/privacy/erase",
        json={"email": "nobody@example.com"},
    )
    assert resp.status_code == 200
    assert resp.json()["deleted"] == 0


async def test_oauth_callback_mock_connect(client: AsyncClient):
    resp = await client.get(
        "/api/integrations/greenhouse/callback",
        params={"code": "test-code", "state": "1:nonce"},
        follow_redirects=False,
    )
    assert resp.status_code == 307
    assert "integrations" in resp.headers["location"]

    items = (await client.get("/api/integrations")).json()
    gh = next(i for i in items if i["provider"] == "greenhouse")
    assert gh["status"] == "connected"
