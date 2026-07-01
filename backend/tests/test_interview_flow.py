from httpx import AsyncClient

from tests.conftest import give_consent, strong_answer, weak_answer

JOB = {
    "title": "Customer Support Specialist",
    "vertical": "support",
    "threshold": 65,
    "rubric": [
        {"name": "Customer empathy", "weight": 3, "skill_type": "soft",
         "question": "Describe a time you turned around an upset customer."},
        {"name": "Problem solving", "weight": 2, "skill_type": "technical",
         "question": "Walk through how you resolved a tricky technical issue."},
    ],
}


async def _create_job(client: AsyncClient) -> dict:
    return (await client.post("/api/jobs", json=JOB)).json()


async def _start(client: AsyncClient, job_id: int, name="Alex", email="alex@example.com") -> dict:
    interview = (
        await client.post(
            f"/api/jobs/{job_id}/interviews",
            json={"candidate_name": name, "candidate_email": email},
        )
    ).json()
    await give_consent(client, interview["id"])
    return interview


async def test_full_interview_advances_and_schedules(client: AsyncClient):
    job = await _create_job(client)
    interview = await _start(client, job["id"])
    assert interview["status"] == "in_progress"
    # Disclosure + first question.
    assert any("AI screening" in m["content"] for m in interview["messages"])

    iid = interview["id"]
    r1 = await client.post(
        f"/api/interviews/{iid}/answer",
        json={"answer": strong_answer("customer", "empathy")},
    )
    assert r1.status_code == 200
    body1 = r1.json()
    assert body1["completed"] is False
    assert body1["next_question"]  # second question served

    r2 = await client.post(
        f"/api/interviews/{iid}/answer",
        json={"answer": strong_answer("problem", "solving", "technical", "issue")},
    )
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["completed"] is True
    result = body2["result"]
    assert result["status"] == "completed"
    assert result["overall_score"] is not None
    assert result["recommendation"] == "advance"
    assert result["scheduled_at"] is not None
    assert result["meeting_link"]
    assert len(result["criteria_scores"]) == 2
    assert all(c["reasoning"] for c in result["criteria_scores"])


async def test_weak_candidate_rejected_not_scheduled(client: AsyncClient):
    job = await _create_job(client)
    iid = (await _start(client, job["id"], email="weak@example.com"))["id"]
    await client.post(f"/api/interviews/{iid}/answer", json={"answer": weak_answer()})
    final = (
        await client.post(f"/api/interviews/{iid}/answer", json={"answer": weak_answer()})
    ).json()
    assert final["completed"] is True
    assert final["result"]["recommendation"] == "reject"
    assert final["result"]["scheduled_at"] is None


async def test_answer_after_completion_conflicts(client: AsyncClient):
    job = await _create_job(client)
    iid = (await _start(client, job["id"]))["id"]
    await client.post(f"/api/interviews/{iid}/answer", json={"answer": strong_answer()})
    await client.post(f"/api/interviews/{iid}/answer", json={"answer": strong_answer()})
    extra = await client.post(
        f"/api/interviews/{iid}/answer", json={"answer": strong_answer()}
    )
    assert extra.status_code == 409


async def test_ranked_candidates_orders_by_score(client: AsyncClient):
    job = await _create_job(client)
    jid = job["id"]

    strong_id = (await _start(client, jid, "Strong", "strong@example.com"))["id"]
    await client.post(f"/api/interviews/{strong_id}/answer",
                      json={"answer": strong_answer("customer", "empathy")})
    await client.post(f"/api/interviews/{strong_id}/answer",
                      json={"answer": strong_answer("problem", "solving", "technical")})

    weak_id = (await _start(client, jid, "Weak", "weak@example.com"))["id"]
    await client.post(f"/api/interviews/{weak_id}/answer", json={"answer": weak_answer()})
    await client.post(f"/api/interviews/{weak_id}/answer", json={"answer": weak_answer()})

    ranked = (await client.get(f"/api/jobs/{jid}/candidates")).json()
    assert [c["candidate_name"] for c in ranked["items"]][:2] == ["Strong", "Weak"]
    assert ranked["items"][0]["overall_score"] >= ranked["items"][1]["overall_score"]


async def test_report_json_and_markdown(client: AsyncClient):
    job = await _create_job(client)
    iid = (await _start(client, job["id"]))["id"]
    await client.post(f"/api/interviews/{iid}/answer",
                      json={"answer": strong_answer("customer", "empathy")})
    await client.post(f"/api/interviews/{iid}/answer",
                      json={"answer": strong_answer("problem", "solving")})

    js = await client.get(f"/api/interviews/{iid}/report")
    assert js.status_code == 200
    data = js.json()
    assert data["compliance"]["human_review_required"] is True
    assert data["candidate"]["name"] == "Alex"
    assert len(data["transcript"]) >= 4
    assert "technical_score" in data["interview"]
    assert "soft_score" in data["interview"]
    assert "integrity_report" in data["interview"]

    md = await client.get(f"/api/interviews/{iid}/report", params={"format": "markdown"})
    assert md.status_code == 200
    assert "# Screening Report" in md.text
    assert "## Scorecard" in md.text
    assert "## Integrity review" in md.text


async def test_video_consent_starts_session(client: AsyncClient):
    job = await _create_job(client)
    interview = (await _start(client, job["id"]))["id"]
    await give_consent(client, interview)
    data = (await client.get(f"/api/interviews/{interview}")).json()
    assert data["video_session"] is not None
    assert data["video_session"]["room_id"].startswith("hireloop-room-")


async def test_speech_answer_with_proctor_events(client: AsyncClient):
    job = await _create_job(client)
    iid = (await _start(client, job["id"]))["id"]
    await give_consent(client, iid)
    await client.post(
        f"/api/interviews/{iid}/answer",
        json={
            "answer": strong_answer("customer", "empathy"),
            "source": "speech",
            "proctor_events": [{"type": "tab_switch", "detail": "stackoverflow.com"}],
        },
    )
    final = (
        await client.post(
            f"/api/interviews/{iid}/answer",
            json={
                "answer": strong_answer("problem", "solving"),
                "source": "speech",
                "proctor_events": [
                    {
                        "type": "screen_ai_tool",
                        "detail": "ChatGPT visible on shared screen",
                    }
                ],
            },
        )
    ).json()
    result = final["result"]
    assert result["integrity_report"]["video_proctoring"] is True
    codes = {f["code"] for f in result["integrity_report"]["flags"]}
    assert "screen_ai_tool" in codes


async def test_interview_with_resume_returns_skill_scores(client: AsyncClient):
    job = await _create_job(client)
    resume = (
        "Customer support lead with empathy training and technical troubleshooting "
        "experience resolving escalations for 3 years."
    )
    interview = (
        await client.post(
            f"/api/jobs/{job['id']}/interviews",
            json={
                "candidate_name": "Sam",
                "candidate_email": "sam@example.com",
                "resume_text": resume,
            },
        )
    ).json()
    await give_consent(client, interview["id"])
    iid = interview["id"]

    assert any("resume" in m["content"].lower() for m in interview["messages"])

    await client.post(
        f"/api/interviews/{iid}/answer",
        json={"answer": strong_answer("customer", "empathy", "support", "escalations")},
    )
    final = (
        await client.post(
            f"/api/interviews/{iid}/answer",
            json={"answer": strong_answer("problem", "solving", "technical", "troubleshooting")},
        )
    ).json()
    result = final["result"]
    assert result["technical_score"] is not None
    assert result["soft_score"] is not None
    assert result["integrity_score"] is not None
    assert result["integrity_report"]["risk_level"] in ("clean", "low", "medium", "high")


async def test_report_unavailable_before_completion(client: AsyncClient):
    job = await _create_job(client)
    iid = (await _start(client, job["id"]))["id"]
    resp = await client.get(f"/api/interviews/{iid}/report")
    assert resp.status_code == 409
