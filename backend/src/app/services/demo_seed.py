"""Populate a rich demo tenant for UI exploration (mock AI, no external APIs)."""

# ruff: noqa: E501

from __future__ import annotations

import random
import secrets
from datetime import datetime, timedelta

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.base import SessionLocal, utcnow
from app.models.billing import PLAN_ENTERPRISE, STATUS_ACTIVE, Subscription
from app.models.candidate import Candidate
from app.models.compliance import (
    APPEAL_OPEN,
    APPEAL_RESOLVED,
    Appeal,
    AuditLog,
    CandidateDemographic,
)
from app.models.integration import ALL_PROVIDERS
from app.models.interview import (
    DECISION_ADVANCED,
    DECISION_ON_HOLD,
    DECISION_REJECTED,
    REC_ADVANCE,
    REC_REJECT,
    STATUS_COMPLETED,
    STATUS_IN_PROGRESS,
    Interview,
    Message,
)
from app.models.job import Job
from app.models.organization import ROLE_OWNER, Organization, OrganizationMember
from app.models.outcome import Outcome
from app.models.passport import Passport
from app.models.user import User
from app.services.ai.interviewer import HeuristicInterviewer
from app.services.integrations import mock_connect
from app.services.scoring import CriterionResult, aggregate_by_skill, decide, infer_skill_type
from app.services.video_session import meet_url_for, new_video_session, pending_video_session

DEMO_EMAIL = "demo@hireloop.example"
DEMO_PASSWORD = "demo12345"
DEMO_NAME = "Demo Recruiter"
DEMO_ORG = "Acme Hiring Demo"

FIRST_NAMES = [
    "Alex", "Jordan", "Sam", "Taylor", "Morgan", "Casey", "Riley", "Avery",
    "Quinn", "Blake", "Drew", "Jamie", "Skyler", "Reese", "Cameron", "Dana",
    "Priya", "Marcus", "Elena", "Noah", "Sofia", "Liam", "Aisha", "Diego",
]
LAST_NAMES = [
    "Chen", "Patel", "Nguyen", "Garcia", "Kim", "Johnson", "Williams", "Brown",
    "Martinez", "Lee", "Singh", "Ali", "Khan", "Rivera", "Thompson", "Clark",
]
GENDERS = ["female", "male", "non_binary", "prefer_not_to_say"]
ETHNICITIES = ["white", "black", "hispanic", "asian", "mixed", "other"]
AGE_BANDS = ["18-24", "25-34", "35-44", "45+"]

JOB_TEMPLATES = [
    {
        "title": "Customer Support Specialist",
        "vertical": "support",
        "threshold": 65,
        "rubric": [
            {
                "name": "Customer empathy",
                "weight": 3,
                "skill_type": "soft",
                "question": "Turn around an upset customer.",
            },
            {
                "name": "Problem solving",
                "weight": 2,
                "skill_type": "technical",
                "question": "Resolve a tricky technical issue.",
            },
        ],
    },
    {
        "title": "Senior Software Engineer",
        "vertical": "engineering",
        "threshold": 72,
        "rubric": [
            {
                "name": "System design",
                "weight": 3,
                "skill_type": "technical",
                "question": "Design a scalable notification service.",
            },
            {
                "name": "Code quality",
                "weight": 2,
                "skill_type": "technical",
                "question": "Review a pull request for maintainability.",
            },
            {
                "name": "Collaboration",
                "weight": 1,
                "skill_type": "soft",
                "question": "Disagree and commit on architecture.",
            },
        ],
    },
    {
        "title": "Account Executive",
        "vertical": "sales",
        "threshold": 68,
        "rubric": [
            {
                "name": "Discovery",
                "weight": 3,
                "skill_type": "technical",
                "question": "Qualify an enterprise prospect.",
            },
            {
                "name": "Closing",
                "weight": 2,
                "skill_type": "soft",
                "question": "Handle pricing objections.",
            },
        ],
    },
    {
        "title": "Data Analyst",
        "vertical": "analytics",
        "threshold": 70,
        "rubric": [
            {
                "name": "SQL fluency",
                "weight": 2,
                "skill_type": "technical",
                "question": "Debug a broken funnel query.",
            },
            {
                "name": "Storytelling",
                "weight": 3,
                "skill_type": "soft",
                "question": "Present insights to executives.",
            },
        ],
    },
    {
        "title": "Product Manager",
        "vertical": "product",
        "threshold": 71,
        "rubric": [
            {
                "name": "Prioritization",
                "weight": 3,
                "skill_type": "technical",
                "question": "Cut scope without losing value.",
            },
            {
                "name": "Stakeholder mgmt",
                "weight": 2,
                "skill_type": "soft",
                "question": "Align sales and engineering.",
            },
        ],
    },
    {
        "title": "UX Designer",
        "vertical": "design",
        "threshold": 67,
        "rubric": [
            {
                "name": "Research",
                "weight": 2,
                "skill_type": "technical",
                "question": "Plan a usability study.",
            },
            {
                "name": "Visual craft",
                "weight": 2,
                "skill_type": "soft",
                "question": "Iterate on a complex dashboard.",
            },
        ],
    },
    {
        "title": "DevOps Engineer",
        "vertical": "engineering",
        "threshold": 73,
        "rubric": [
            {
                "name": "Reliability",
                "weight": 3,
                "skill_type": "technical",
                "question": "Respond to a production incident.",
            },
            {
                "name": "Automation",
                "weight": 2,
                "skill_type": "technical",
                "question": "Reduce toil in deployments.",
            },
        ],
    },
    {
        "title": "HR Business Partner",
        "vertical": "people",
        "threshold": 64,
        "rubric": [
            {
                "name": "Coaching",
                "weight": 3,
                "skill_type": "soft",
                "question": "Support a underperforming manager.",
            },
            {
                "name": "Policy",
                "weight": 1,
                "skill_type": "soft",
                "question": "Handle a sensitive employee issue.",
            },
        ],
    },
    {
        "title": "Marketing Manager",
        "vertical": "marketing",
        "threshold": 66,
        "rubric": [
            {
                "name": "Campaign strategy",
                "weight": 3,
                "skill_type": "technical",
                "question": "Launch a product with limited budget.",
            },
            {
                "name": "Measurement",
                "weight": 2,
                "skill_type": "technical",
                "question": "Prove ROI on a channel.",
            },
        ],
    },
    {
        "title": "Financial Analyst",
        "vertical": "finance",
        "threshold": 69,
        "rubric": [
            {
                "name": "Modeling",
                "weight": 3,
                "skill_type": "technical",
                "question": "Build a scenario forecast.",
            },
            {
                "name": "Communication",
                "weight": 2,
                "skill_type": "soft",
                "question": "Explain variance to leadership.",
            },
        ],
    },
    {
        "title": "Security Engineer",
        "vertical": "security",
        "threshold": 74,
        "rubric": [
            {
                "name": "Threat modeling",
                "weight": 3,
                "skill_type": "technical",
                "question": "Review a new API surface.",
            },
            {
                "name": "Incident response",
                "weight": 2,
                "skill_type": "technical",
                "question": "Contain a credential leak.",
            },
        ],
    },
    {
        "title": "Operations Coordinator",
        "vertical": "operations",
        "threshold": 63,
        "rubric": [
            {
                "name": "Process improvement",
                "weight": 2,
                "skill_type": "technical",
                "question": "Fix a recurring bottleneck.",
            },
            {
                "name": "Cross-team coordination",
                "weight": 3,
                "skill_type": "soft",
                "question": "Run a multi-team launch.",
            },
        ],
    },
]

# Pinned on Customer Support Specialist — easy to find in ranked list / reports.
SHOWCASE_CANDIDATES = [
    {
        "name": "Jordan Lee",
        "email": "jordan.lee.showcase.clean@demo-candidates.example",
        "overall": 86.0,
        "tech_delta": 4,
        "soft_delta": 6,
        "integrity_profile": "clean",
    },
    {
        "name": "Casey Morgan (AI flags)",
        "email": "casey.morgan.showcase.ai@demo-candidates.example",
        "overall": 41.0,
        "tech_delta": -8,
        "soft_delta": -5,
        "integrity_profile": "ai_cheat",
    },
    {
        "name": "Riley Patel (resume mismatch)",
        "email": "riley.patel.showcase.mismatch@demo-candidates.example",
        "overall": 58.0,
        "tech_delta": -15,
        "soft_delta": 8,
        "integrity_profile": "resume_mismatch",
    },
    {
        "name": "Avery Kim (strong tech, weak soft)",
        "email": "avery.kim.showcase.split@demo-candidates.example",
        "overall": 71.0,
        "tech_delta": 14,
        "soft_delta": -18,
        "integrity_profile": "low_risk",
    },
    {
        "name": "Sam Rivera (screen cheat)",
        "email": "sam.rivera.showcase.screen@demo-candidates.example",
        "overall": 52.0,
        "tech_delta": -10,
        "soft_delta": -5,
        "integrity_profile": "video_screen_cheat",
    },
    {
        "name": "Taylor Brooks (tab switching)",
        "email": "taylor.brooks.showcase.tabs@demo-candidates.example",
        "overall": 48.0,
        "tech_delta": -12,
        "soft_delta": -8,
        "integrity_profile": "video_tab_cheat",
    },
]

RESUME_BY_VERTICAL: dict[str, str] = {
    "support": (
        "Customer support lead with 4 years in SaaS. Trained in empathy and de-escalation, "
        "resolved 40+ escalations weekly, maintained 95% CSAT, and debugged billing and "
        "integration issues for enterprise clients."
    ),
    "engineering": (
        "Senior engineer with 6 years building distributed systems in Python and Go. "
        "Led API redesign serving 2M daily requests, improved reliability to 99.95%, "
        "and mentored engineers on system design, code review, and incident response."
    ),
    "sales": (
        "Enterprise AE with 5 years closing six-figure deals. Ran discovery with economic "
        "buyers, handled pricing objections, and exceeded quota 110% for three consecutive years."
    ),
    "analytics": (
        "Data analyst skilled in SQL, funnel debugging, and executive storytelling. "
        "Built dashboards used by C-suite and improved conversion reporting accuracy by 30%."
    ),
    "product": (
        "Product manager with 7 years prioritizing roadmaps and aligning sales and engineering. "
        "Shipped three major launches with measurable revenue impact and clear stakeholder buy-in."
    ),
    "design": (
        "UX designer with usability research and visual craft across complex dashboards. "
        "Ran moderated studies, iterated on information architecture, and raised task success 22%."
    ),
    "people": (
        "HR business partner coaching managers and handling sensitive policy matters. "
        "Supported underperforming leaders with structured plans and improved retention 12%."
    ),
    "marketing": (
        "Marketing manager launching campaigns on limited budget with rigorous ROI measurement. "
        "Proved channel ROI with attribution modeling and grew pipeline 45% year over year."
    ),
    "finance": (
        "Financial analyst building scenario forecasts and explaining variance to leadership. "
        "Owned quarterly models for a $40M business unit with forecast error under 3%."
    ),
    "security": (
        "Security engineer with threat modeling and incident response experience. "
        "Reviewed new API surfaces, contained credential leaks, and reduced MTTR by 40%."
    ),
    "operations": (
        "Operations coordinator improving processes and running multi-team launches. "
        "Fixed recurring bottlenecks and coordinated cross-functional rollouts on tight deadlines."
    ),
}

INTEGRITY_PROFILES: dict[str, dict] = {
    "clean": {
        "score": 96.0,
        "risk_level": "clean",
        "flags": [],
        "summary": "No integrity flags detected. Standard human review still applies.",
    },
    "low_risk": {
        "score": 78.0,
        "risk_level": "low",
        "flags": [
            {
                "code": "uniform_answers",
                "severity": "low",
                "message": "Answers are very similar across questions — limited independent elaboration.",
                "evidence": "Average term overlap 73% across answers",
            }
        ],
        "summary": "Integrity score 78/100 — 1 flag(s) detected; review alongside the transcript.",
    },
    "ai_cheat": {
        "score": 40.0,
        "risk_level": "high",
        "flags": [
            {
                "code": "ai_template_language",
                "severity": "high",
                "message": "Answer contains phrasing commonly associated with AI-generated text.",
                "evidence": "Q1: matched 'as an ai'",
            },
            {
                "code": "uniform_answers",
                "severity": "low",
                "message": "Answers are very similar across questions — limited independent elaboration.",
                "evidence": "Average term overlap 81% across answers",
            },
        ],
        "summary": (
            "Integrity score 40/100 — multiple flags warrant recruiter review "
            "before advancing this candidate."
        ),
    },
    "resume_mismatch": {
        "score": 62.0,
        "risk_level": "medium",
        "flags": [
            {
                "code": "resume_skill_mismatch",
                "severity": "medium",
                "message": "Resume claims relevant experience but the answer does not reference it.",
                "evidence": "Q2 (Problem solving): no resume term overlap",
            }
        ],
        "summary": "Integrity score 62/100 — 1 flag(s) detected; review alongside the transcript.",
    },
    "paste_wall": {
        "score": 55.0,
        "risk_level": "medium",
        "flags": [
            {
                "code": "paste_wall",
                "severity": "medium",
                "message": "Answer is unusually long — may indicate pasted content.",
                "evidence": "Q1: 412 words (threshold 350)",
            }
        ],
        "summary": "Integrity score 55/100 — 1 flag(s) detected; review alongside the transcript.",
    },
    "video_screen_cheat": {
        "score": 28.0,
        "risk_level": "high",
        "flags": [
            {
                "code": "screen_ai_tool",
                "severity": "high",
                "message": "AI assistant window detected on shared screen during answer.",
                "evidence": "ChatGPT window visible on shared display during Q2",
            },
            {
                "code": "script_reading",
                "severity": "medium",
                "message": "Speech pattern suggests reading from a script or second screen.",
                "evidence": "Monotone delivery with 4.2s pauses between phrases",
            },
        ],
        "summary": (
            "Integrity score 28/100 — video proctoring detected screen-based cheating; "
            "recruiter review required."
        ),
        "video_proctoring": True,
    },
    "video_tab_cheat": {
        "score": 34.0,
        "risk_level": "high",
        "flags": [
            {
                "code": "excessive_tab_switching",
                "severity": "high",
                "message": "Candidate switched browser tabs repeatedly during the video call.",
                "evidence": "9 tab switches detected during interview",
            },
            {
                "code": "gaze_off_camera",
                "severity": "low",
                "message": "Candidate looked away from camera for extended period.",
                "evidence": "Looked off-camera for 22s during technical question",
            },
        ],
        "summary": (
            "Integrity score 34/100 — multiple video/tab proctoring flags; "
            "review recording and transcript."
        ),
        "video_proctoring": True,
    },
}

RNG = random.Random(42)


def _rand_dt(days_back: int = 90) -> datetime:
    offset = RNG.randint(0, days_back * 24 * 3600)
    return utcnow() - timedelta(seconds=offset)


def _criteria_scores(
    job: Job,
    overall: float,
    *,
    tech_delta: float = 0,
    soft_delta: float = 0,
) -> list[dict]:
    out = []
    for c in job.rubric:
        skill = infer_skill_type(c)
        jitter = RNG.uniform(-8, 8)
        delta = tech_delta if skill == "technical" else soft_delta
        score = max(20.0, min(98.0, overall + delta + jitter))
        out.append(
            {
                "name": c["name"],
                "weight": c["weight"],
                "score": round(score, 1),
                "reasoning": (
                    f"Mock {skill} score for {c['name']}: substance, resume alignment, "
                    "and relevance assessed offline."
                ),
                "skill_type": skill,
            }
        )
    return out


def _skill_scores(criteria: list[dict]) -> tuple[float | None, float | None]:
    results = [
        CriterionResult(
            name=c["name"],
            weight=c["weight"],
            score=c["score"],
            reasoning="",
            skill_type=c["skill_type"],
        )
        for c in criteria
    ]
    return aggregate_by_skill(results)


def _demo_video_session(interview_id: int, profile: str | None) -> dict:
    vs = new_video_session(interview_id)
    vs["utterance_count"] = RNG.randint(2, 8)
    events: list[dict] = []
    if profile == "video_screen_cheat":
        vs["screen_shared"] = True
        events = [
            {"type": "screen_share_started", "detail": "Candidate shared entire screen"},
            {
                "type": "screen_ai_tool",
                "detail": "ChatGPT window visible on shared display during Q2",
                "severity": "high",
            },
            {
                "type": "script_reading",
                "detail": "Monotone delivery with 4.2s pauses between phrases",
                "severity": "medium",
            },
        ]
    elif profile == "video_tab_cheat":
        events = [{"type": "tab_switch", "detail": f"Tab switch #{n}"} for n in range(1, 10)]
        events.append(
            {
                "type": "gaze_off_camera",
                "detail": "Looked off-camera for 22s during technical question",
            }
        )
    elif profile in ("ai_cheat", "resume_mismatch"):
        events = [{"type": "tab_switch", "detail": "Switched to chat.openai.com"}]
    vs["proctor_events"] = events
    return vs


def _attach_agent_metadata(
    interview: Interview,
    *,
    completed: bool,
    in_progress_slot: int = 0,
) -> None:
    """Mock autonomous agent status for recruiter pipeline UI."""
    vs = dict(interview.video_session or pending_video_session(interview.id))
    meet = interview.meeting_link or meet_url_for(interview.id)
    invite_at = interview.created_at + timedelta(minutes=RNG.randint(1, 5))
    if completed:
        vs["agent"] = {
            "status": "completed",
            "invite_sent_at": invite_at.isoformat(),
            "meet_url": meet,
            "started_at": (invite_at + timedelta(minutes=2)).isoformat(),
            "completed_at": interview.completed_at.isoformat() if interview.completed_at else None,
            "recommendation": interview.recommendation,
            "overall_score": interview.overall_score,
        }
    else:
        states = ["invite_sent", "waiting_candidate", "interviewing"]
        vs["agent"] = {
            "status": states[in_progress_slot % len(states)],
            "invite_sent_at": invite_at.isoformat(),
            "meet_url": meet,
        }
        if vs["agent"]["status"] == "interviewing":
            vs["agent"]["started_at"] = (invite_at + timedelta(minutes=3)).isoformat()
    interview.video_session = vs


def _mock_integrity(overall: float) -> dict:
    roll = RNG.random()
    if overall < 45 or roll < 0.08:
        return dict(INTEGRITY_PROFILES["ai_cheat"])
    if overall < 58 or roll < 0.16:
        return dict(INTEGRITY_PROFILES["resume_mismatch"])
    if overall < 65 or roll < 0.22:
        return dict(INTEGRITY_PROFILES["paste_wall"])
    if roll < 0.35:
        return dict(INTEGRITY_PROFILES["low_risk"])
    return dict(INTEGRITY_PROFILES["clean"])


def _mock_resume(job: Job) -> str:
    return RESUME_BY_VERTICAL.get(
        job.vertical,
        (
            f"Experienced candidate for {job.title}. "
            "Led cross-functional initiatives with measurable outcomes and stakeholder collaboration."
        ),
    )


def _mock_intro(job: Job, resume: str) -> str:
    return (
        f"Hi — I'm HireLoop's AI screening assistant for {job.title}. "
        "Your answers are scored on technical and soft skills using a structured rubric.\n\n"
        f"I've reviewed your resume and will tailor follow-up questions to your background.\n\n"
        f"Resume highlights: {resume[:120]}…"
    )


def _mock_question(criterion: dict, resume: str) -> str:
    question = criterion["question"]
    snippet = " ".join(resume.split()[:10])
    skill = infer_skill_type(criterion)
    if skill == "technical":
        return f"Based on your resume ({snippet}…), {question}"
    return f"Drawing on your experience ({snippet}…), {question}"


def _mock_answer(criterion: dict, resume: str, profile: str) -> str:
    skill = infer_skill_type(criterion)
    name = criterion["name"].lower()
    if profile == "ai_cheat":
        return (
            "As an AI language model I cannot provide personal experience, but certainly! "
            "In conclusion, empathy and problem solving are important in customer support."
        )
    if profile == "paste_wall":
        filler = (
            "I documented each step, measured outcomes weekly, and collaborated with engineering. "
        ) * 18
        return filler + "This improved customer empathy scores by 18 points over 90 days."
    if profile == "resume_mismatch" and skill == "technical":
        return (
            "I would start by listening carefully to the customer, acknowledge their frustration, "
            "and use calm communication to rebuild trust over two follow-up calls."
        )
    if skill == "soft" or "empathy" in name or "collaboration" in name or "stakeholder" in name:
        return (
            "I de-escalated an enterprise billing dispute over three calls, used empathy training "
            "from my support lead role, and improved CSAT from 72 to 91 within 30 days."
        )
    return (
        "I debugged a tricky integration issue using logs and SQL, coordinated with engineering "
        "on a Python API fix, and reduced repeat escalations by 40% over 12 weeks."
    )


def _mock_summary(
    name: str,
    overall: float,
    technical: float | None,
    soft: float | None,
    integrity: dict,
    recommendation: str,
) -> str:
    verb = {
        REC_ADVANCE: "is recommended to advance",
        REC_REJECT: "did not meet the bar",
    }.get(recommendation, "needs human review")
    parts = [f"Overall {overall}/100 — {name} {verb}."]
    if technical is not None:
        parts.append(f"Technical {technical}/100.")
    if soft is not None:
        parts.append(f"Soft skills {soft}/100.")
    parts.append(integrity["summary"])
    return " ".join(parts)


def _candidate_name() -> str:
    return f"{RNG.choice(FIRST_NAMES)} {RNG.choice(LAST_NAMES)}"


def _candidate_email(name: str, n: int) -> str:
    slug = name.lower().replace(" ", ".")
    return f"{slug}.{n}@demo-candidates.example"


async def _clear_demo(session: AsyncSession) -> None:
    user = await session.scalar(select(User).where(User.email == DEMO_EMAIL))
    if user is None:
        return
    memberships = list(
        await session.scalars(select(OrganizationMember).where(OrganizationMember.user_id == user.id))
    )
    org_ids = {m.organization_id for m in memberships}
    for org_id in org_ids:
        interview_ids = list(
            await session.scalars(
                select(Interview.id).join(Job, Interview.job_id == Job.id).where(Job.organization_id == org_id)
            )
        )
        if interview_ids:
            await session.execute(delete(Passport).where(Passport.source_interview_id.in_(interview_ids)))
        await session.execute(delete(Organization).where(Organization.id == org_id))
    await session.execute(delete(User).where(User.id == user.id))
    await session.commit()


async def seed_demo(*, force: bool = False) -> dict:
    """Create demo recruiter, org, jobs, and ~400 mock interviews."""
    settings = get_settings()
    async with SessionLocal() as session:
        existing = await session.scalar(select(User).where(User.email == DEMO_EMAIL))
        if existing and not force:
            org = await session.scalar(
                select(Organization)
                .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
                .where(OrganizationMember.user_id == existing.id)
            )
            job_count = (
                await session.scalar(
                    select(func.count()).select_from(Job).where(Job.organization_id == org.id)
                )
                if org
                else 0
            )
            if job_count and job_count > 0:
                stale = await session.scalar(
                    select(Interview.id)
                    .join(Job, Interview.job_id == Job.id)
                    .where(
                        Job.organization_id == org.id,
                        Interview.status == STATUS_COMPLETED,
                        or_(
                            Interview.video_session.is_(None),
                            Interview.meeting_link.is_(None),
                        ),
                    )
                    .limit(1)
                )
                if stale is None:
                    return {
                        "status": "exists",
                        "email": DEMO_EMAIL,
                        "password": DEMO_PASSWORD,
                        "jobs": job_count,
                        "message": "Demo data already present. Set FORCE_RESEED=1 to rebuild.",
                    }
            # Stale or partial demo — rebuild.
            force = True

        if force and existing:
            await _clear_demo(session)

        user = User(
            name=DEMO_NAME,
            email=DEMO_EMAIL,
            hashed_password=hash_password(DEMO_PASSWORD),
        )
        session.add(user)
        await session.flush()

        org = Organization(name=DEMO_ORG, slug=f"acme-demo-{secrets.token_hex(3)}")
        session.add(org)
        await session.flush()
        session.add(OrganizationMember(organization_id=org.id, user_id=user.id, role=ROLE_OWNER))
        session.add(
            Subscription(
                organization_id=org.id,
                plan_code=PLAN_ENTERPRISE,
                status=STATUS_ACTIVE,
                external_id=f"mock-sub-{org.id}",
            )
        )

        for provider in sorted(ALL_PROVIDERS):
            await mock_connect(session, org.id, provider)

        jobs: list[Job] = []
        for tmpl in JOB_TEMPLATES:
            job = Job(
                organization_id=org.id,
                title=tmpl["title"],
                description=f"Demo role — {tmpl['title']} at {DEMO_ORG}.",
                vertical=tmpl["vertical"],
                rubric=tmpl["rubric"],
                threshold=tmpl["threshold"],
                created_at=_rand_dt(120),
            )
            session.add(job)
            jobs.append(job)
        await session.flush()

        interview_count = 0
        appeal_count = 0
        passport_count = 0
        candidate_serial = 0
        integrity_flagged = 0
        resumes_seeded = 0

        for job_idx, job in enumerate(jobs):
            per_job = RNG.randint(30, 38)
            in_progress_slots = 3
            for i in range(per_job):
                candidate_serial += 1
                completed = i < per_job - in_progress_slots

                showcase = (
                    job_idx == 0 and i < len(SHOWCASE_CANDIDATES) and completed
                )
                if showcase:
                    spec = SHOWCASE_CANDIDATES[i]
                    name = spec["name"]
                    email = spec["email"]
                    overall = spec["overall"]
                    tech_delta = spec["tech_delta"]
                    soft_delta = spec["soft_delta"]
                    integrity_profile = spec["integrity_profile"]
                else:
                    name = _candidate_name()
                    email = _candidate_email(name, candidate_serial)
                    overall = round(RNG.uniform(38, 96), 1)
                    tech_delta = 0
                    soft_delta = 0
                    integrity_profile = None

                resume = _mock_resume(job) if completed else None
                if resume:
                    resumes_seeded += 1

                candidate = Candidate(
                    name=name,
                    email=email,
                    resume_text=resume,
                    created_at=_rand_dt(100),
                )
                session.add(candidate)
                await session.flush()

                recommendation = decide(overall, job.threshold, settings.review_band) if completed else None
                criteria = (
                    _criteria_scores(
                        job,
                        overall,
                        tech_delta=tech_delta,
                        soft_delta=soft_delta,
                    )
                    if completed
                    else None
                )
                technical_score, soft_score = _skill_scores(criteria) if criteria else (None, None)
                if integrity_profile:
                    integrity = dict(INTEGRITY_PROFILES[integrity_profile])
                elif completed:
                    integrity = _mock_integrity(overall)
                else:
                    integrity = None
                if integrity and integrity.get("flags"):
                    integrity_flagged += 1

                created = _rand_dt(80)
                interview = Interview(
                    job_id=job.id,
                    candidate_id=candidate.id,
                    status=STATUS_COMPLETED if completed else STATUS_IN_PROGRESS,
                    current_index=len(job.rubric) if completed else RNG.randint(0, len(job.rubric) - 1),
                    overall_score=overall if completed else None,
                    technical_score=technical_score,
                    soft_score=soft_score,
                    recommendation=recommendation,
                    summary=(
                        _mock_summary(
                            name,
                            overall,
                            technical_score,
                            soft_score,
                            integrity,
                            recommendation or REC_REJECT,
                        )
                        if completed and integrity and recommendation
                        else None
                    ),
                    criteria_scores=criteria,
                    integrity_score=integrity["score"] if integrity else None,
                    integrity_report=integrity,
                    video_session=None,
                    consent_acknowledged=True,
                    consented_at=created + timedelta(minutes=2),
                    scheduled_at=(created + timedelta(days=2)) if completed and recommendation == REC_ADVANCE else None,
                    meeting_link=None,
                    created_at=created,
                    completed_at=created + timedelta(minutes=RNG.randint(15, 45)) if completed else None,
                )

                if completed and RNG.random() < 0.72:
                    roll = RNG.random()
                    if roll < 0.55:
                        interview.final_decision = DECISION_ADVANCED
                    elif roll < 0.78:
                        interview.final_decision = DECISION_REJECTED
                    else:
                        interview.final_decision = DECISION_ON_HOLD
                    interview.decided_by = DEMO_EMAIL
                    interview.decided_at = interview.completed_at + timedelta(hours=RNG.randint(4, 72))

                session.add(interview)
                await session.flush()
                interview_count += 1
                interview.meeting_link = meet_url_for(interview.id)
                if not completed:
                    interview.video_session = pending_video_session(interview.id)

                if completed:
                    vprofile = integrity_profile
                    if not vprofile and RNG.random() < 0.2:
                        vprofile = RNG.choice(["video_tab_cheat", "video_screen_cheat"])
                    interview.video_session = _demo_video_session(interview.id, vprofile)

                slot = max(0, i - (per_job - in_progress_slots)) if not completed else 0
                _attach_agent_metadata(interview, completed=completed, in_progress_slot=slot)

                order = 0
                profile = integrity_profile or "clean"
                interviewer = HeuristicInterviewer()
                resume_text = resume or ""
                if completed and resume:
                    session.add(
                        Message(
                            interview_id=interview.id,
                            role="ai",
                            content=_mock_intro(job, resume),
                            criterion=None,
                            order=order,
                        )
                    )
                else:
                    session.add(
                        Message(
                            interview_id=interview.id,
                            role="ai",
                            content=interviewer.intro(job.title, resume_text or None),
                            criterion=None,
                            order=order,
                        )
                    )
                for idx, crit in enumerate(job.rubric):
                    if not completed and idx > interview.current_index:
                        break
                    order += 1
                    q_content = (
                        _mock_question(crit, resume)
                        if completed and resume
                        else interviewer.question_for(crit, resume_text or None)
                    )
                    session.add(
                        Message(
                            interview_id=interview.id,
                            role="ai",
                            content=q_content,
                            criterion=crit["name"],
                            source="speech" if completed else "chat",
                            order=order,
                        )
                    )
                    if completed or idx < interview.current_index:
                        order += 1
                        answer_content = (
                            _mock_answer(crit, resume or "", profile)
                            if completed
                            else (
                                "In my previous role I led a cross-functional initiative for three months, "
                                "improved outcomes by 35%, and documented learnings for the team."
                            )
                        )
                        session.add(
                            Message(
                                interview_id=interview.id,
                                role="candidate",
                                content=answer_content,
                                criterion=crit["name"],
                                source="speech",
                                order=order,
                            )
                        )

                if completed and RNG.random() < 0.85:
                    session.add(
                        CandidateDemographic(
                            interview_id=interview.id,
                            consent=True,
                            attributes={
                                "gender": RNG.choice(GENDERS),
                                "ethnicity": RNG.choice(ETHNICITIES),
                                "age_band": RNG.choice(AGE_BANDS),
                            },
                        )
                    )

                if completed and RNG.random() < 0.65:
                    perf = round(max(30, min(99, overall + RNG.uniform(-15, 10))), 1)
                    hired = perf >= 60 and recommendation != REC_REJECT
                    session.add(
                        Outcome(
                            interview_id=interview.id,
                            hired=hired,
                            performance_rating=perf,
                            retained_90d=RNG.random() > 0.15 if hired else False,
                            notes="Mock post-hire outcome for validity analytics.",
                            recorded_by=DEMO_EMAIL,
                            created_at=interview.completed_at + timedelta(days=RNG.randint(30, 120)),
                        )
                    )

                if completed and appeal_count < 14 and RNG.random() < 0.045:
                    resolved = appeal_count >= 3
                    session.add(
                        Appeal(
                            interview_id=interview.id,
                            reason="I believe my experience was not fully reflected in the mock score.",
                            status=APPEAL_RESOLVED if resolved else APPEAL_OPEN,
                            resolution_note="Reviewed rubric weighting; decision upheld." if resolved else None,
                            resolved_by=DEMO_EMAIL if resolved else None,
                            created_at=interview.completed_at + timedelta(days=1),
                            resolved_at=interview.completed_at + timedelta(days=5) if resolved else None,
                        )
                    )
                    appeal_count += 1

                if completed and passport_count < 28 and recommendation == REC_ADVANCE and RNG.random() < 0.14:
                    session.add(
                        Passport(
                            token=secrets.token_urlsafe(24),
                            candidate_email=email,
                            candidate_name=name,
                            source_interview_id=interview.id,
                            job_title=job.title,
                            overall_score=overall,
                            recommendation=recommendation,
                            criteria_scores=interview.criteria_scores,
                            consent=True,
                            issued_at=interview.completed_at + timedelta(days=RNG.randint(1, 14)),
                        )
                    )
                    passport_count += 1

                session.add(
                    AuditLog(
                        interview_id=interview.id,
                        actor="hireloop-agent" if completed else "system",
                        action="agent.completed" if completed else "interview.started",
                        detail={
                            "mock": True,
                            "overall_score": overall,
                            "technical_score": technical_score,
                            "soft_score": soft_score,
                            "integrity_score": integrity["score"] if integrity else None,
                            "recommendation": recommendation,
                        }
                        if completed
                        else {"mock": True, "agent": "invite_sent"},
                        created_at=interview.completed_at if completed else interview.created_at,
                    )
                )
                if completed:
                    session.add(
                        AuditLog(
                            interview_id=interview.id,
                            actor="hireloop-agent",
                            action="agent.invite_sent",
                            detail={"to": email, "meet_url": interview.meeting_link},
                            created_at=interview.created_at + timedelta(minutes=1),
                        )
                    )

        await session.commit()

        return {
            "status": "created",
            "email": DEMO_EMAIL,
            "password": DEMO_PASSWORD,
            "organization": DEMO_ORG,
            "jobs": len(jobs),
            "interviews": interview_count,
            "appeals": appeal_count,
            "passports": passport_count,
            "resumes_seeded": resumes_seeded,
            "integrity_flagged": integrity_flagged,
            "showcase_candidates": [s["name"] for s in SHOWCASE_CANDIDATES],
            "ai_provider": settings.ai_provider,
            "message": (
                "Log in at /login with the demo credentials. Open Customer Support Specialist "
                "for showcase candidates including Jordan Lee, Casey Morgan, Sam Rivera (screen cheat), "
                "and Taylor Brooks (tab switching)."
            ),
        }
