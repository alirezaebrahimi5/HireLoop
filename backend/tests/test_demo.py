"""Demo seed and analytics overview."""

from httpx import AsyncClient
from sqlalchemy import select

from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.job import Job
from app.services.demo_seed import DEMO_EMAIL, DEMO_PASSWORD, SHOWCASE_CANDIDATES


async def test_demo_seed_creates_data():
    from app.db.base import SessionLocal
    from app.services.demo_seed import seed_demo

    result = await seed_demo(force=True)
    assert result["status"] == "created"
    assert result["jobs"] == 12
    assert result["interviews"] >= 350
    assert result["resumes_seeded"] >= 350
    assert result["integrity_flagged"] >= 30
    assert len(result["showcase_candidates"]) == len(SHOWCASE_CANDIDATES)

    async with SessionLocal() as session:
        job = await session.scalar(
            select(Job).where(Job.title == "Customer Support Specialist")
        )
        assert job is not None
        for spec in SHOWCASE_CANDIDATES:
            interview = await session.scalar(
                select(Interview)
                .join(Candidate, Interview.candidate_id == Candidate.id)
                .where(Candidate.email == spec["email"])
            )
            assert interview is not None
            assert interview.technical_score is not None
            assert interview.soft_score is not None
            assert interview.integrity_report is not None
            assert interview.integrity_score is not None


async def test_demo_seed_recovers_from_partial_seed():
    from app.db.base import SessionLocal
    from app.models.user import User
    from app.services.demo_seed import DEMO_EMAIL, seed_demo

    async with SessionLocal() as session:
        session.add(
            User(
                name="Demo Recruiter",
                email=DEMO_EMAIL,
                hashed_password="unused",
            )
        )
        await session.commit()

    result = await seed_demo(force=False)
    assert result["status"] == "created"
    assert result["jobs"] == 12
    assert result["interviews"] >= 350


async def test_analytics_overview_for_demo(client: AsyncClient):
    from app.services.demo_seed import seed_demo

    await seed_demo(force=True)
    login = await client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    resp = await client.get(
        "/api/analytics/overview",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["jobs"] == 12
    assert body["summary"]["interviews"] >= 350
    assert body["ai_provider"] == "heuristic"
    assert len(body["jobs"]) == 12

    ranked = await client.get(
        f"/api/jobs/{body['jobs'][0]['job_id']}/candidates",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ranked.status_code == 200
    first = ranked.json()["items"][0]
    assert "technical_score" in first
    assert "integrity_score" in first
