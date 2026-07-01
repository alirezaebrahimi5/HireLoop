from httpx import AsyncClient

from app.services.validity import pearson
from tests.conftest import give_consent, strong_answer, weak_answer

JOB = {
    "title": "Support Specialist",
    "vertical": "support",
    "threshold": 65,
    "rubric": [
        {"name": "Empathy", "weight": 3, "question": "Describe calming an upset customer."},
        {"name": "Problem solving", "weight": 2, "question": "Resolve a tricky issue."},
    ],
}


async def _job(client: AsyncClient) -> int:
    return (await client.post("/api/jobs", json=JOB)).json()["id"]


async def _start(client: AsyncClient, jid: int, name: str, email: str) -> int:
    return (
        await client.post(
            f"/api/jobs/{jid}/interviews",
            json={"candidate_name": name, "candidate_email": email},
        )
    ).json()["id"]


async def _run(
    client: AsyncClient, anon: AsyncClient, jid: int, name: str, email: str, strong: bool
):
    iid = await _start(client, jid, name, email)
    await give_consent(anon, iid)
    if strong:
        a1 = strong_answer("customer", "empathy", "upset", "calming")
        a2 = strong_answer("problem", "solving", "resolve", "tricky", "issue")
    else:
        a1 = a2 = weak_answer()
    await anon.post(f"/api/interviews/{iid}/answer", json={"answer": a1})
    await anon.post(f"/api/interviews/{iid}/answer", json={"answer": a2})
    return iid


def test_pearson_basic():
    assert pearson([1, 2, 3], [1, 2, 3]) == 1.0
    assert pearson([1, 2, 3], [3, 2, 1]) == -1.0
    assert pearson([1], [1]) is None


async def test_validity_loop(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    # High scorers get good outcomes; low scorers get poor outcomes -> positive validity.
    for i in range(3):
        iid = await _run(client, anon_client, jid, f"S{i}", f"s{i}@x.com", strong=True)
        await client.post(f"/api/interviews/{iid}/outcome",
                          json={"hired": True, "performance_rating": 90})
    for i in range(3):
        iid = await _run(client, anon_client, jid, f"W{i}", f"w{i}@x.com", strong=False)
        await client.post(f"/api/interviews/{iid}/outcome",
                          json={"hired": False, "performance_rating": 20})

    rep = await client.get(f"/api/jobs/{jid}/validity")
    assert rep.status_code == 200
    data = rep.json()
    assert data["sample_size"] == 6
    assert data["sufficient"] is True
    assert data["overall_correlation"] is not None
    assert data["overall_correlation"] > 0.5


async def test_outcome_requires_completed(client: AsyncClient):
    jid = await _job(client)
    iid = await _start(client, jid, "Alex", "alex@x.com")
    resp = await client.post(f"/api/interviews/{iid}/outcome", json={"hired": True})
    assert resp.status_code == 409


async def test_passport_issue_and_verify(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    iid = await _run(client, anon_client, jid, "Alex", "alex@x.com", strong=True)

    issued = await anon_client.post(f"/api/interviews/{iid}/passport")
    assert issued.status_code == 201
    body = issued.json()
    token = body["token"]
    assert body["share_url"].endswith(token)

    verify = await anon_client.get(f"/api/passport/{token}")
    assert verify.status_code == 200
    v = verify.json()
    assert v["verified"] is True
    assert v["job_title"] == JOB["title"]
    assert v["overall_score"] > 0
    assert "candidate_email" not in v  # public view omits PII beyond name

    assert (await anon_client.get("/api/passport/nope")).status_code == 404


async def test_passport_requires_completed(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    iid = await _start(client, jid, "Alex", "alex@x.com")
    await give_consent(anon_client, iid)
    resp = await anon_client.post(f"/api/interviews/{iid}/passport")
    assert resp.status_code == 409


async def test_calendar_ics(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    iid = await _run(client, anon_client, jid, "Alex", "alex@x.com", strong=True)
    ics = await anon_client.get(f"/api/interviews/{iid}/calendar.ics")
    assert ics.status_code == 200
    assert "text/calendar" in ics.headers["content-type"]
    assert "BEGIN:VCALENDAR" in ics.text
    assert "BEGIN:VEVENT" in ics.text


async def test_calendar_ics_requires_schedule(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    iid = await _run(client, anon_client, jid, "Weak", "w@x.com", strong=False)
    resp = await anon_client.get(f"/api/interviews/{iid}/calendar.ics")
    assert resp.status_code == 409


async def test_export_csv_and_ats(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    iid = await _run(client, anon_client, jid, "Alex", "alex@x.com", strong=True)

    csv_resp = await client.get(f"/api/jobs/{jid}/export")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "candidate_email" in csv_resp.text
    assert "alex@x.com" in csv_resp.text

    ats = await client.post(f"/api/interviews/{iid}/export-to-ats")
    assert ats.status_code == 200
    assert ats.json()["provider"] == "noop"


async def test_export_requires_auth(anon_client: AsyncClient, client: AsyncClient):
    jid = await _job(client)
    assert (await anon_client.get(f"/api/jobs/{jid}/export")).status_code == 401
    assert (await anon_client.get(f"/api/jobs/{jid}/validity")).status_code == 401
