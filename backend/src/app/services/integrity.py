"""Interview integrity / cheat-detection heuristics.

These are transparent, rule-based signals — not a black-box verdict. Recruiters
review flags alongside the transcript before any adverse action.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.services.scoring import _keywords, infer_skill_type

AI_TEMPLATE_PHRASES = (
    "as an ai",
    "language model",
    "i cannot provide",
    "certainly!",
    "great question",
    "in conclusion",
    "it is important to note",
    "as a large language model",
    "i don't have personal experience",
)

PASTE_WORD_THRESHOLD = 350
VERBATIM_MIN_CHARS = 80


@dataclass(frozen=True)
class IntegrityFlag:
    code: str
    severity: str  # low | medium | high
    message: str
    evidence: str

    def to_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "evidence": self.evidence,
        }


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def _longest_shared_substring(a: str, b: str, min_len: int) -> str | None:
    """Find a contiguous substring of at least min_len chars shared by a and b."""
    a_norm = re.sub(r"\s+", " ", a.lower().strip())
    b_norm = re.sub(r"\s+", " ", b.lower().strip())
    if len(a_norm) < min_len or len(b_norm) < min_len:
        return None
    # Sliding window on the shorter string.
    short, long = (a_norm, b_norm) if len(a_norm) <= len(b_norm) else (b_norm, a_norm)
    for size in range(min(len(short), 400), min_len - 1, -1):
        for start in range(0, len(short) - size + 1):
            chunk = short[start : start + size]
            if chunk in long:
                return chunk[:120] + ("…" if len(chunk) > 120 else "")
    return None


def analyze_proctor_events(events: list[dict[str, Any]]) -> list[IntegrityFlag]:
    """Flags from video/screen proctoring signals."""
    if not events:
        return []

    flags: list[IntegrityFlag] = []
    tab_switches = sum(1 for e in events if e.get("type") == "tab_switch")
    if tab_switches >= 8:
        flags.append(
            IntegrityFlag(
                code="excessive_tab_switching",
                severity="high",
                message="Candidate switched browser tabs repeatedly during the video call.",
                evidence=f"{tab_switches} tab switches detected during interview",
            )
        )
    elif tab_switches >= 4:
        flags.append(
            IntegrityFlag(
                code="tab_switching",
                severity="medium",
                message="Multiple tab switches observed — may indicate external lookup.",
                evidence=f"{tab_switches} tab switches during video session",
            )
        )

    for ev in events:
        etype = ev.get("type", "")
        if etype == "screen_ai_tool":
            flags.append(
                IntegrityFlag(
                    code="screen_ai_tool",
                    severity="high",
                    message="AI assistant window detected on shared screen during answer.",
                    evidence=ev.get("detail", "AI tool visible on screen share"),
                )
            )
        elif etype == "screen_notes_paste":
            flags.append(
                IntegrityFlag(
                    code="screen_notes_paste",
                    severity="medium",
                    message="Large pasted text block detected on shared screen.",
                    evidence=ev.get("detail", "Paste event on screen share"),
                )
            )
        elif etype == "gaze_off_camera":
            flags.append(
                IntegrityFlag(
                    code="gaze_off_camera",
                    severity="low",
                    message="Candidate looked away from camera for extended period.",
                    evidence=ev.get("detail", "Gaze off-camera"),
                )
            )
        elif etype == "external_display":
            flags.append(
                IntegrityFlag(
                    code="external_display",
                    severity="high",
                    message="Secondary display or mirror detected during proctored call.",
                    evidence=ev.get("detail", "External display signal"),
                )
            )
        elif etype == "script_reading":
            flags.append(
                IntegrityFlag(
                    code="script_reading",
                    severity="medium",
                    message="Speech pattern suggests reading from a script or second screen.",
                    evidence=ev.get("detail", "Monotone/script reading pattern"),
                )
            )

    return flags


def _merge_integrity_reports(
    text_report: dict[str, Any], proctor_flags: list[IntegrityFlag]
) -> dict[str, Any]:
    if not proctor_flags:
        return text_report

    all_flags = list(text_report.get("flags") or [])
    seen = {f["code"] for f in all_flags}
    for flag in proctor_flags:
        d = flag.to_dict()
        if d["code"] not in seen:
            all_flags.append(d)
            seen.add(d["code"])

    deductions = {"high": 30, "medium": 18, "low": 8}
    score = 100.0
    for flag in all_flags:
        score -= deductions.get(flag.get("severity", "low"), 10)
    score = round(max(0.0, min(100.0, score)), 1)

    if score >= 85:
        risk_level = "clean"
    elif score >= 70:
        risk_level = "low"
    elif score >= 50:
        risk_level = "medium"
    else:
        risk_level = "high"

    if not all_flags:
        summary = text_report.get("summary", "")
    elif risk_level == "high":
        summary = (
            f"Integrity score {score}/100 — text and video proctoring flags warrant "
            "recruiter review before advancing."
        )
    else:
        summary = (
            f"Integrity score {score}/100 — {len(all_flags)} flag(s) from transcript "
            "and video/screen analysis; review alongside recording."
        )

    return {
        "score": score,
        "risk_level": risk_level,
        "flags": all_flags,
        "summary": summary,
        "video_proctoring": True,
    }


def analyze_integrity(
    answers: list[str],
    resume_text: str | None,
    rubric: list[dict],
    proctor_events: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return integrity score (0–100, higher = cleaner) plus explainable flags."""
    flags: list[IntegrityFlag] = []
    cleaned = [(a or "").strip() for a in answers]

    # AI / template phrasing.
    for i, answer in enumerate(cleaned):
        lower = answer.lower()
        for phrase in AI_TEMPLATE_PHRASES:
            if phrase in lower:
                flags.append(
                    IntegrityFlag(
                        code="ai_template_language",
                        severity="high",
                        message=(
                            "Answer contains phrasing commonly associated with "
                            "AI-generated text."
                        ),
                        evidence=f"Q{i + 1}: matched '{phrase}'",
                    )
                )
                break

    # Paste-wall: unusually long single answers.
    for i, answer in enumerate(cleaned):
        words = len(answer.split())
        if words >= PASTE_WORD_THRESHOLD:
            flags.append(
                IntegrityFlag(
                    code="paste_wall",
                    severity="medium",
                    message="Answer is unusually long — may indicate pasted content.",
                    evidence=f"Q{i + 1}: {words} words (threshold {PASTE_WORD_THRESHOLD})",
                )
            )

    # Verbatim resume copying.
    if resume_text and resume_text.strip():
        resume = resume_text.strip()
        for i, answer in enumerate(cleaned):
            if not answer:
                continue
            shared = _longest_shared_substring(answer, resume, VERBATIM_MIN_CHARS)
            if shared:
                flags.append(
                    IntegrityFlag(
                        code="resume_verbatim",
                        severity="medium",
                        message="Answer repeats a large block of text from the resume.",
                        evidence=f"Q{i + 1}: '{shared}'",
                    )
                )

    # Resume–answer mismatch on technical criteria.
    if resume_text and resume_text.strip():
        resume_kw = _keywords(resume_text)
        for i, (answer, criterion) in enumerate(zip(cleaned, rubric, strict=False)):
            if infer_skill_type(criterion) != "technical":
                continue
            answer_kw = _keywords(answer)
            crit_kw = _keywords(f"{criterion.get('name', '')} {criterion.get('question', '')}")
            resume_relevant = resume_kw & (crit_kw | _keywords(answer[:200]))
            answer_word_count = len(answer.split())
            if (
                len(resume_relevant) >= 2
                and len(answer_kw & resume_kw) == 0
                and answer_word_count >= 15
            ):
                flags.append(
                    IntegrityFlag(
                        code="resume_skill_mismatch",
                        severity="medium",
                        message=(
                            "Resume claims relevant experience but the answer "
                            "does not reference it."
                        ),
                        evidence=(
                            f"Q{i + 1} ({criterion.get('name', 'criterion')}): "
                            "no resume term overlap"
                        ),
                    )
                )

    # Uniform / copy-paste answers across questions.
    if len(cleaned) >= 2:
        kw_sets = [_keywords(a) for a in cleaned if a]
        if len(kw_sets) >= 2:
            sims = []
            for i in range(len(kw_sets)):
                for j in range(i + 1, len(kw_sets)):
                    sims.append(_jaccard(kw_sets[i], kw_sets[j]))
            avg_sim = sum(sims) / len(sims)
            if avg_sim >= 0.72:
                flags.append(
                    IntegrityFlag(
                        code="uniform_answers",
                        severity="low",
                        message=(
                            "Answers are very similar across questions — "
                            "limited independent elaboration."
                        ),
                        evidence=f"Average term overlap {avg_sim:.0%} across answers",
                    )
                )

    # Score: start at 100, deduct by severity.
    deductions = {"high": 30, "medium": 18, "low": 8}
    score = 100.0
    for flag in flags:
        score -= deductions.get(flag.severity, 10)
    score = round(max(0.0, min(100.0, score)), 1)

    if score >= 85:
        risk_level = "clean"
    elif score >= 70:
        risk_level = "low"
    elif score >= 50:
        risk_level = "medium"
    else:
        risk_level = "high"

    if not flags:
        summary = "No integrity flags detected. Standard human review still applies."
    elif risk_level == "high":
        summary = (
            f"Integrity score {score}/100 — multiple flags warrant recruiter review "
            "before advancing this candidate."
        )
    else:
        summary = (
            f"Integrity score {score}/100 — {len(flags)} flag(s) detected; "
            "review alongside the transcript."
        )

    return _merge_integrity_reports(
        {
            "score": score,
            "risk_level": risk_level,
            "flags": [f.to_dict() for f in flags],
            "summary": summary,
        },
        analyze_proctor_events(proctor_events or []),
    )
