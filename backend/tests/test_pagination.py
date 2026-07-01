"""Pagination on job and candidate lists."""

from httpx import AsyncClient

from tests.test_jobs import VALID_JOB


async def test_jobs_pagination(client: AsyncClient):
    for i in range(3):
        await client.post("/api/jobs", json={**VALID_JOB, "title": f"Role {i}"})

    page1 = await client.get("/api/jobs?page=1&page_size=2")
    assert page1.status_code == 200
    body = page1.json()
    assert len(body["items"]) == 2
    assert body["total"] == 3
    assert body["pages"] == 2
    assert body["page"] == 1

    page2 = await client.get("/api/jobs?page=2&page_size=2")
    assert len(page2.json()["items"]) == 1


async def test_candidates_pagination(client: AsyncClient):
    job_id = (await client.post("/api/jobs", json=VALID_JOB)).json()["id"]
    for i in range(5):
        await client.post(
            f"/api/jobs/{job_id}/interviews",
            json={"candidate_name": f"C{i}", "candidate_email": f"c{i}@example.com"},
        )

    resp = await client.get(f"/api/jobs/{job_id}/candidates?page=1&page_size=2")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) == 2
    assert body["total"] == 5
    assert body["pages"] == 3
