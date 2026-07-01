"""Audit-ready report builder (JSON + Markdown)."""

from __future__ import annotations

from typing import Any

from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.job import Job

COMPLIANCE_NOTE = (
    "This screening used a fixed structured rubric applied identically to every "
    "candidate. Each criterion score is accompanied by its reasoning. Technical and "
    "soft skill scores are computed separately from tagged rubric criteria. Integrity "
    "flags are heuristic signals for recruiter review — not automatic disqualifiers. "
    "The full transcript is retained and a human reviewer must confirm the "
    "recommendation before any hiring decision. Scores are decision-support, not a "
    "final decision."
)


def build_report(job: Job, candidate: Candidate, interview: Interview) -> dict[str, Any]:
    resume_excerpt = None
    if candidate.resume_text:
        text = candidate.resume_text.strip()
        resume_excerpt = text[:500] + ("…" if len(text) > 500 else "")

    return {
        "job": {
            "id": job.id,
            "title": job.title,
            "vertical": job.vertical,
            "threshold": job.threshold,
        },
        "candidate": {
            "id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
            "resume_excerpt": resume_excerpt,
            "has_resume": bool(candidate.resume_text),
        },
        "interview": {
            "id": interview.id,
            "status": interview.status,
            "overall_score": interview.overall_score,
            "technical_score": interview.technical_score,
            "soft_score": interview.soft_score,
            "recommendation": interview.recommendation,
            "summary": interview.summary,
            "scheduled_at": interview.scheduled_at.isoformat() if interview.scheduled_at else None,
            "meeting_link": interview.meeting_link,
            "criteria_scores": interview.criteria_scores or [],
            "integrity_score": interview.integrity_score,
            "integrity_report": interview.integrity_report,
            "video_session": interview.video_session,
        },
        "transcript": [
            {
                "role": m.role,
                "criterion": m.criterion,
                "content": m.content,
                "source": getattr(m, "source", "chat"),
            }
            for m in interview.messages
        ],
        "compliance": {
            "human_review_required": True,
            "structured_interview": True,
            "explainable_scoring": True,
            "integrity_review_recommended": bool(
                interview.integrity_report
                and interview.integrity_report.get("risk_level") in ("medium", "high")
            ),
            "note": COMPLIANCE_NOTE,
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    job = report["job"]
    cand = report["candidate"]
    itv = report["interview"]
    lines: list[str] = [
        f"# Screening Report — {cand['name']}",
        "",
        f"**Role:** {job['title']} ({job['vertical']})  ",
        f"**Recommendation:** {itv['recommendation']}  ",
        f"**Overall score:** {itv['overall_score']} / 100 (threshold {job['threshold']})  ",
    ]
    if itv.get("technical_score") is not None:
        lines.append(f"**Technical score:** {itv['technical_score']} / 100  ")
    if itv.get("soft_score") is not None:
        lines.append(f"**Soft skills score:** {itv['soft_score']} / 100  ")
    if itv.get("integrity_score") is not None:
        lines.append(f"**Integrity score:** {itv['integrity_score']} / 100  ")
    if cand.get("has_resume"):
        lines.append("**Resume provided:** yes  ")
    if itv["scheduled_at"]:
        lines.append(
            f"**Next interview scheduled:** {itv['scheduled_at']} — {itv['meeting_link']}  "
        )
    lines += ["", f"_{itv['summary'] or ''}_", "", "## Scorecard", ""]
    lines.append("| Criterion | Type | Weight | Score | Reasoning |")
    lines.append("|-----------|------|-------:|------:|-----------|")
    for c in itv["criteria_scores"]:
        skill = c.get("skill_type") or "—"
        lines.append(
            f"| {c['name']} | {skill} | {c['weight']} | {c['score']} | {c['reasoning']} |"
        )

    integrity = itv.get("integrity_report")
    if integrity:
        lines += ["", "## Integrity review", "", f"_{integrity.get('summary', '')}_", ""]
        if integrity.get("video_proctoring"):
            lines.append("**Video proctoring:** enabled (screen + tab analysis)  ")
            lines.append("")
        flags = integrity.get("flags") or []
        if flags:
            lines.append("| Code | Severity | Finding | Evidence |")
            lines.append("|------|----------|---------|----------|")
            for f in flags:
                lines.append(
                    f"| {f['code']} | {f['severity']} | {f['message']} | {f['evidence']} |"
                )
        else:
            lines.append("_No integrity flags detected._")

    if cand.get("resume_excerpt"):
        lines += ["", "## Resume excerpt", "", cand["resume_excerpt"], ""]

    lines += ["", "## Transcript", ""]
    for m in report["transcript"]:
        who = "AI" if m["role"] == "ai" else cand["name"]
        lines.append(f"**{who}:** {m['content']}")
        lines.append("")
    lines += ["## Compliance", "", report["compliance"]["note"]]
    return "\n".join(lines)
