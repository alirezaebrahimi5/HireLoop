from httpx import AsyncClient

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


async def _start(client: AsyncClient, job_id: int, name: str, email: str) -> int:
    return (
        await client.post(
            f"/api/jobs/{job_id}/interviews",
            json={"candidate_name": name, "candidate_email": email},
        )
    ).json()["id"]


async def _complete(anon: AsyncClient, iid: int, strong: bool) -> dict:
    if strong:
        a1 = strong_answer("customer", "empathy", "upset", "calming")
        a2 = strong_answer("problem", "solving", "resolve", "tricky", "issue")
    else:
        a1 = a2 = weak_answer()
    await anon.post(f"/api/interviews/{iid}/answer", json={"answer": a1})
    return (await anon.post(f"/api/interviews/{iid}/answer", json={"answer": a2})).json()


async def test_consent_required_before_answering(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    iid = await _start(client, jid, "Alex", "alex@example.com")

    blocked = await anon_client.post(
        f"/api/interviews/{iid}/answer", json={"answer": strong_answer("x")}
    )
    assert blocked.status_code == 409

    await give_consent(anon_client, iid)
    ok = await anon_client.post(
        f"/api/interviews/{iid}/answer", json={"answer": strong_answer("customer")}
    )
    assert ok.status_code == 200


async def test_consent_requires_both_acks(anon_client: AsyncClient, client: AsyncClient):
    jid = await _job(client)
    iid = await _start(client, jid, "Alex", "alex@example.com")
    bad = await anon_client.post(
        f"/api/interviews/{iid}/consent",
        json={"ai_disclosure_ack": True, "data_consent": False},
    )
    assert bad.status_code == 400


async def test_human_decision_and_audit(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    iid = await _start(client, jid, "Alex", "alex@example.com")
    await give_consent(anon_client, iid)
    await _complete(anon_client, iid, strong=True)

    dec = await client.post(
        f"/api/interviews/{iid}/decision", json={"decision": "rejected", "note": "Culture fit"}
    )
    assert dec.status_code == 200
    assert dec.json()["final_decision"] == "rejected"

    bad = await client.post(f"/api/interviews/{iid}/decision", json={"decision": "bogus"})
    assert bad.status_code == 400

    audit = await client.get(f"/api/interviews/{iid}/audit")
    assert audit.status_code == 200
    actions = {e["action"] for e in audit.json()}
    assert "consent.acknowledged" in actions
    assert "interview.scored" in actions
    assert "decision.recorded" in actions

    # Audit is recruiter-only.
    assert (await anon_client.get(f"/api/interviews/{iid}/audit")).status_code == 401


async def test_appeal_lifecycle(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)
    iid = await _start(client, jid, "Alex", "alex@example.com")
    await give_consent(anon_client, iid)
    await _complete(anon_client, iid, strong=False)

    appeal = await anon_client.post(
        f"/api/interviews/{iid}/appeal", json={"reason": "I was nervous, please re-review."}
    )
    assert appeal.status_code == 201
    appeal_id = appeal.json()["id"]

    open_list = await client.get("/api/appeals", params={"status": "open"})
    assert any(a["id"] == appeal_id for a in open_list.json())

    resolved = await client.post(
        f"/api/appeals/{appeal_id}/resolve",
        json={"resolution_note": "Re-reviewed by hiring manager."},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    # Submitting an appeal is candidate-facing (no auth); listing is not.
    assert (await anon_client.get("/api/appeals")).status_code == 401


async def test_adverse_impact_flags_disparity(client: AsyncClient, anon_client: AsyncClient):
    jid = await _job(client)

    # Group A: strong answers -> advance. Group B: weak answers -> reject.
    for i in range(3):
        iid = await _start(client, jid, f"A{i}", f"a{i}@example.com")
        await give_consent(anon_client, iid)
        await anon_client.post(
            f"/api/interviews/{iid}/demographics",
            json={"consent": True, "attributes": {"group": "A"}},
        )
        await _complete(anon_client, iid, strong=True)

    for i in range(3):
        iid = await _start(client, jid, f"B{i}", f"b{i}@example.com")
        await give_consent(anon_client, iid)
        await anon_client.post(
            f"/api/interviews/{iid}/demographics",
            json={"consent": True, "attributes": {"group": "B"}},
        )
        await _complete(anon_client, iid, strong=False)

    report = await client.get(f"/api/jobs/{jid}/adverse-impact")
    assert report.status_code == 200
    data = report.json()
    assert data["sample_size"] == 6
    group_attr = next(a for a in data["attributes"] if a["attribute"] == "group")
    assert group_attr["has_adverse_impact"] is True
    group_b = next(g for g in group_attr["groups"] if g["group"] == "B")
    assert group_b["adverse"] is True
    assert group_b["impact_ratio"] == 0.0


async def test_demographics_requires_consent(anon_client: AsyncClient, client: AsyncClient):
    jid = await _job(client)
    iid = await _start(client, jid, "Alex", "alex@example.com")
    bad = await anon_client.post(
        f"/api/interviews/{iid}/demographics",
        json={"consent": False, "attributes": {"group": "A"}},
    )
    assert bad.status_code == 400
