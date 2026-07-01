from httpx import AsyncClient

VALID_JOB = {
    "title": "Customer Support Specialist",
    "description": "High-volume support role.",
    "vertical": "support",
    "threshold": 65,
    "rubric": [
        {"name": "Customer empathy", "weight": 3,
         "question": "Describe a time you turned around an upset customer."},
        {"name": "Problem solving", "weight": 2,
         "question": "Walk through how you resolved a tricky technical issue."},
    ],
}


async def test_create_and_get_job(client: AsyncClient):
    resp = await client.post("/api/jobs", json=VALID_JOB)
    assert resp.status_code == 201
    job = resp.json()
    assert job["id"] > 0
    assert len(job["rubric"]) == 2

    got = await client.get(f"/api/jobs/{job['id']}")
    assert got.status_code == 200
    assert got.json()["title"] == VALID_JOB["title"]


async def test_create_job_rejects_empty_rubric(client: AsyncClient):
    payload = {**VALID_JOB, "rubric": []}
    resp = await client.post("/api/jobs", json=payload)
    assert resp.status_code == 422


async def test_create_job_rejects_duplicate_criteria(client: AsyncClient):
    payload = {
        **VALID_JOB,
        "rubric": [
            {"name": "Empathy", "weight": 1, "question": "Q1"},
            {"name": "empathy", "weight": 1, "question": "Q2"},
        ],
    }
    resp = await client.post("/api/jobs", json=payload)
    assert resp.status_code == 422


async def test_list_jobs_counts_candidates(client: AsyncClient):
    job_id = (await client.post("/api/jobs", json=VALID_JOB)).json()["id"]
    await client.post(
        f"/api/jobs/{job_id}/interviews",
        json={"candidate_name": "Alex", "candidate_email": "alex@example.com"},
    )
    resp = await client.get("/api/jobs")
    assert resp.status_code == 200
    body = resp.json()
    summary = next(j for j in body["items"] if j["id"] == job_id)
    assert summary["candidate_count"] == 1
    assert body["total"] >= 1


async def test_get_missing_job_404(client: AsyncClient):
    resp = await client.get("/api/jobs/99999")
    assert resp.status_code == 404
