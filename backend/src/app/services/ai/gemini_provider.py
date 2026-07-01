"""Optional Gemini-backed interviewer.

Uses Gemini for natural recruiter dialogue (intro + questions) and rubric scoring.
Falls back to the deterministic heuristic on error/timeout.
"""

from __future__ import annotations

import json

from app.core.config import Settings
from app.core.logging import get_logger
from app.services.ai.interviewer import HeuristicInterviewer
from app.services.gemini_client import extract_text, generate_content_sync
from app.services.scoring import CriterionResult

logger = get_logger(__name__)

_INTRO_PROMPT = (
    "You are Jordan, a warm professional recruiter on a live video screening call.\n"
    "Write a spoken greeting (2-3 short sentences) for a candidate interviewing for {job_title}.\n"
    "Introduce yourself as Jordan, mention this is an AI-assisted first-round screening, "
    "and that a human reviewer makes the final hiring decision.\n"
    "{resume_note}\n"
    "Do not ask interview questions yet — only welcome them naturally.\n"
    "Respond with ONLY what Jordan would say out loud, no labels or markdown."
)

_QUESTION_PROMPT = (
    "You are Jordan, a warm professional recruiter on a live video call.\n"
    "Ask this interview question naturally in your own words (1-2 sentences max). "
    "Stay faithful to the rubric intent.\n\n"
    "Criterion: {name}\n"
    "Rubric question: {question}\n"
    "{resume_note}\n"
    "Respond with ONLY the question Jordan would say out loud, no labels or quotes."
)

_SCORE_PROMPT = (
    "You are a fair, structured hiring screener. Score the candidate's answer to a "
    "single rubric criterion from 0-100 and give one sentence of reasoning. Judge only "
    "job-relevant substance; ignore demographics, names, and writing flourish. "
    'Respond as JSON: {{"score": <number>, "reasoning": "<text>"}}.\n\n'
    "Criterion: {name}\nQuestion: {question}\nAnswer: {answer}"
)


class GeminiInterviewer(HeuristicInterviewer):
    """Gemini dialogue + scoring with deterministic fallback from HeuristicInterviewer."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def intro(self, job_title: str, resume_text: str | None = None) -> str:
        resume_note = ""
        if resume_text and resume_text.strip():
            resume_note = (
                "Mention briefly that you've reviewed their resume and will tailor "
                "follow-up questions to their background."
            )
        try:
            prompt = _INTRO_PROMPT.format(job_title=job_title, resume_note=resume_note)
            response = generate_content_sync(
                self._settings,
                model=self._settings.gemini_model,
                prompt=prompt,
            )
            text = extract_text(response).strip()
            if text:
                return text
        except Exception as exc:  # pragma: no cover - network dependent
            logger.warning("gemini intro failed, falling back to heuristic: %s", exc)
        return super().intro(job_title, resume_text)

    def question_for(self, criterion: dict, resume_text: str | None = None) -> str:
        resume_note = ""
        if resume_text and resume_text.strip():
            resume_note = f"Resume context (use lightly): {resume_text[:1200]}"
        try:
            prompt = _QUESTION_PROMPT.format(
                name=criterion.get("name", ""),
                question=criterion.get("question", ""),
                resume_note=resume_note,
            )
            response = generate_content_sync(
                self._settings,
                model=self._settings.gemini_model,
                prompt=prompt,
            )
            text = extract_text(response).strip()
            if text:
                return text
        except Exception as exc:  # pragma: no cover - network dependent
            logger.warning("gemini question failed, falling back to heuristic: %s", exc)
        return super().question_for(criterion, resume_text)

    def score_answer(
        self, answer: str, criterion: dict, resume_text: str | None = None
    ) -> CriterionResult:
        try:
            resume_block = ""
            if resume_text and resume_text.strip():
                resume_block = f"\nResume context: {resume_text[:1500]}"
            prompt = _SCORE_PROMPT.format(
                name=criterion.get("name", ""),
                question=criterion.get("question", ""),
                answer=answer,
            ) + resume_block

            response = generate_content_sync(
                self._settings,
                model=self._settings.gemini_model,
                prompt=prompt,
                response_mime_type="application/json",
            )
            raw = extract_text(response) or "{}"
            data = json.loads(raw)
            score = max(0.0, min(100.0, float(data["score"])))
            reasoning = str(data.get("reasoning", "")).strip() or "Scored by model."
            from app.services.scoring import infer_skill_type

            return CriterionResult(
                name=criterion["name"],
                weight=float(criterion["weight"]),
                score=round(score, 1),
                reasoning=reasoning,
                skill_type=infer_skill_type(criterion),
            )
        except Exception as exc:  # pragma: no cover - network dependent
            logger.warning("gemini scoring failed, falling back to heuristic: %s", exc)
            return super().score_answer(answer, criterion, resume_text)
