"""Interviewer abstraction.

`HeuristicInterviewer` is the default: it runs fully offline and deterministically,
so the product (and its tests) never depend on a live LLM. It conducts a *structured*
interview — the same rubric-derived questions for every candidate — which is both
higher-signal and far more defensible against bias claims than free-form chat.

When a resume is provided, questions are personalized with resume keywords and
scoring considers resume alignment.
"""

from __future__ import annotations

from typing import Protocol

from app.core.config import Settings, get_settings
from app.services.scoring import (
    CriterionResult,
    aggregate_by_skill,
    infer_skill_type,
    score_answer,
)
from app.services.scoring import _keywords as keywords


class Interviewer(Protocol):
    def intro(self, job_title: str, resume_text: str | None = None) -> str: ...

    def question_for(self, criterion: dict, resume_text: str | None = None) -> str: ...

    def score_answer(
        self, answer: str, criterion: dict, resume_text: str | None = None
    ) -> CriterionResult: ...

    def summarize(
        self,
        overall: float,
        recommendation: str,
        results: list[CriterionResult],
        technical_score: float | None = None,
        soft_score: float | None = None,
        integrity_summary: str | None = None,
    ) -> str: ...


class HeuristicInterviewer:
    """Deterministic, explainable interviewer. No network calls."""

    DISCLOSURE = (
        "Hi — I'm HireLoop's AI screening assistant. This is an automated first-round "
        "interview. Your answers are scored against a structured rubric (technical and "
        "soft skills), the full transcript is saved, and a human reviewer makes the "
        "final call before any decision. Let's begin."
    )

    def intro(self, job_title: str, resume_text: str | None = None) -> str:
        base = f"{self.DISCLOSURE}\n\nYou're interviewing for: {job_title}."
        if resume_text and resume_text.strip():
            return (
                f"{base}\n\nI've reviewed your resume and will tailor follow-up "
                "questions to your background."
            )
        return base

    def question_for(self, criterion: dict, resume_text: str | None = None) -> str:
        question = criterion["question"]
        if not resume_text or not resume_text.strip():
            return question
        resume_kw = list(keywords(resume_text))[:4]
        if not resume_kw:
            return question
        skill = infer_skill_type(criterion)
        focus = ", ".join(resume_kw)
        prefix = (
            f"Based on your resume ({focus}), "
            if skill == "technical"
            else f"Drawing on your background in {focus}, "
        )
        return f"{prefix}{question}"

    def score_answer(
        self, answer: str, criterion: dict, resume_text: str | None = None
    ) -> CriterionResult:
        return score_answer(answer, criterion, resume_text)

    def summarize(
        self,
        overall: float,
        recommendation: str,
        results: list[CriterionResult],
        technical_score: float | None = None,
        soft_score: float | None = None,
        integrity_summary: str | None = None,
    ) -> str:
        if not results:
            return "No criteria scored."
        ordered = sorted(results, key=lambda r: r.score, reverse=True)
        strongest = ordered[0]
        weakest = ordered[-1]
        verb = {
            "advance": "is recommended to advance",
            "review": "is borderline and needs human review",
            "reject": "did not meet the bar",
        }.get(recommendation, "was evaluated")

        tech, soft = technical_score, soft_score
        if tech is None and soft is None:
            tech, soft = aggregate_by_skill(results)

        parts = [
            f"Overall {overall}/100 — candidate {verb}.",
        ]
        if tech is not None:
            parts.append(f"Technical {tech}/100.")
        if soft is not None:
            parts.append(f"Soft skills {soft}/100.")
        parts.append(
            f"Strongest: {strongest.name} ({strongest.score}). "
            f"Weakest: {weakest.name} ({weakest.score}). "
            "A human reviewer should confirm before any action."
        )
        if integrity_summary:
            parts.append(integrity_summary)
        return " ".join(parts)


def get_interviewer(settings: Settings | None = None) -> Interviewer:
    settings = settings or get_settings()
    if settings.ai_provider == "gemini" and settings.gemini_api_key:
        try:
            from app.services.ai.gemini_provider import GeminiInterviewer

            return GeminiInterviewer(settings)
        except Exception:  # pragma: no cover - falls back if SDK/config missing
            return HeuristicInterviewer()
    if settings.ai_provider == "openai" and settings.openai_api_key:
        try:
            from app.services.ai.openai_provider import OpenAIInterviewer

            return OpenAIInterviewer(settings)
        except Exception:  # pragma: no cover - falls back if SDK/config missing
            return HeuristicInterviewer()
    return HeuristicInterviewer()
