"""Transparent, deterministic scoring.

Every score is explainable: it decomposes into substance (did the candidate say
enough), specificity (concrete detail / metrics), and relevance (overlap with the
criterion). This is intentionally a glass box — a black-box score on a hiring
decision is both a legal and an ethical liability. An LLM provider can refine the
phrasing later, but the contract (per-criterion score + human-readable reasoning)
stays the same.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models.interview import REC_ADVANCE, REC_REJECT, REC_REVIEW

SKILL_TECHNICAL = "technical"
SKILL_SOFT = "soft"

_SOFT_KEYWORDS = {
    "empathy", "communication", "collaboration", "stakeholder", "coaching",
    "leadership", "teamwork", "culture", "conflict", "feedback", "mentoring",
    "influence", "relationship", "listening", "emotional", "people", "soft",
}
_TECH_KEYWORDS = {
    "design", "code", "coding", "sql", "system", "technical", "api", "debug",
    "architecture", "deploy", "automation", "security", "model", "data",
    "engineering", "algorithm", "infrastructure", "reliability", "incident",
}

_WORD_RE = re.compile(r"[a-zA-Z]{3,}")
_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "have", "had", "was", "were",
    "you", "your", "our", "their", "they", "she", "his", "her", "him", "are",
    "but", "not", "from", "what", "when", "how", "why", "who", "which",
    "describe", "time", "tell", "about", "give", "example",
}


@dataclass(frozen=True)
class CriterionResult:
    name: str
    weight: float
    score: float
    reasoning: str
    skill_type: str = SKILL_SOFT


def infer_skill_type(criterion: dict) -> str:
    """Resolve skill bucket from explicit rubric tag or name/question heuristics."""
    explicit = criterion.get("skill_type")
    if explicit in (SKILL_TECHNICAL, SKILL_SOFT):
        return explicit
    text = f"{criterion.get('name', '')} {criterion.get('question', '')}".lower()
    soft_hits = sum(1 for kw in _SOFT_KEYWORDS if kw in text)
    tech_hits = sum(1 for kw in _TECH_KEYWORDS if kw in text)
    if tech_hits > soft_hits:
        return SKILL_TECHNICAL
    if soft_hits > 0:
        return SKILL_SOFT
    return SKILL_TECHNICAL


def _keywords(text: str) -> set[str]:
    return {w.lower() for w in _WORD_RE.findall(text) if w.lower() not in _STOPWORDS}


def score_answer(
    answer: str,
    criterion: dict,
    resume_text: str | None = None,
) -> CriterionResult:
    """Score a single answer against a rubric criterion, with reasoning."""
    answer = (answer or "").strip()
    words = answer.split()
    n = len(words)
    skill_type = infer_skill_type(criterion)

    # Substance: rewards a complete answer, saturating around ~60 words (max 50).
    substance = min(n / 60.0, 1.0) * 50.0

    # Specificity: concrete signals — numbers/metrics (max 20).
    has_number = bool(re.search(r"\d", answer))
    specificity = 20.0 if has_number else 0.0

    # Relevance: overlap between answer terms and the criterion (max 30).
    criterion_kw = _keywords(f"{criterion.get('name', '')} {criterion.get('question', '')}")
    answer_kw = _keywords(answer)
    overlap = len(answer_kw & criterion_kw)
    relevance = min(overlap * 6.0, 30.0)

    # Resume alignment: bonus when answer references resume claims (max 10).
    resume_overlap = 0
    if resume_text and resume_text.strip():
        resume_kw = _keywords(resume_text)
        resume_overlap = len(answer_kw & resume_kw)
    resume_bonus = min(resume_overlap * 2.5, 10.0) if resume_text else 0.0

    score = round(
        max(0.0, min(100.0, substance + specificity + relevance + resume_bonus)), 1
    )

    if n == 0:
        reasoning = "No answer provided."
    else:
        parts = [
            f"{n} words ({'substantive' if n >= 40 else 'brief'})",
            "cites concrete detail/metrics" if has_number else "no concrete metrics",
            f"{overlap} relevant term(s) to the criterion",
            f"{skill_type} skill",
        ]
        if resume_text:
            parts.append(
                f"{resume_overlap} resume-aligned term(s)"
                if resume_overlap
                else "no resume alignment detected"
            )
        reasoning = "; ".join(parts) + "."

    return CriterionResult(
        name=criterion["name"],
        weight=float(criterion["weight"]),
        score=score,
        reasoning=reasoning,
        skill_type=skill_type,
    )


def aggregate(results: list[CriterionResult]) -> float:
    """Weighted average overall score (0-100)."""
    total_weight = sum(r.weight for r in results)
    if total_weight <= 0:
        return 0.0
    return round(sum(r.score * r.weight for r in results) / total_weight, 1)


def aggregate_by_skill(results: list[CriterionResult]) -> tuple[float | None, float | None]:
    """Return (technical_score, soft_score) as weighted averages, or None if empty."""
    tech = [r for r in results if r.skill_type == SKILL_TECHNICAL]
    soft = [r for r in results if r.skill_type == SKILL_SOFT]
    tech_score = aggregate(tech) if tech else None
    soft_score = aggregate(soft) if soft else None
    return tech_score, soft_score


def decide(overall: float, threshold: float, review_band: float) -> str:
    """Map an overall score to a recommendation. Human review is always required."""
    if overall >= threshold:
        return REC_ADVANCE
    if overall >= threshold - review_band:
        return REC_REVIEW
    return REC_REJECT
