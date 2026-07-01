"""Optional OpenAI-backed interviewer.

Implements the `Interviewer` protocol. Questions stay rubric-derived (structured =
fairer + more defensible); the LLM adds nuance to scoring. Every LLM call degrades
gracefully to the deterministic heuristic on error/timeout, so a flaky model never
breaks the loop.
"""

from __future__ import annotations

import json

from app.core.config import Settings
from app.core.logging import get_logger
from app.services.ai.interviewer import HeuristicInterviewer
from app.services.scoring import CriterionResult

logger = get_logger(__name__)

_SCORE_PROMPT = (
    "You are a fair, structured hiring screener. Score the candidate's answer to a "
    "single rubric criterion from 0-100 and give one sentence of reasoning. Judge only "
    "job-relevant substance; ignore demographics, names, and writing flourish. "
    'Respond as JSON: {{"score": <number>, "reasoning": "<text>"}}.\n\n'
    "Criterion: {name}\nQuestion: {question}\nAnswer: {answer}"
)


class OpenAIInterviewer(HeuristicInterviewer):
    """LLM scoring with a deterministic fallback inherited from HeuristicInterviewer."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        from openai import OpenAI  # imported lazily; only when this provider is used

        self._client = OpenAI(api_key=settings.openai_api_key)

    def score_answer(
        self, answer: str, criterion: dict, resume_text: str | None = None
    ) -> CriterionResult:
        try:
            resume_block = ""
            if resume_text and resume_text.strip():
                resume_block = f"\nResume context: {resume_text[:1500]}"
            resp = self._client.chat.completions.create(
                model=self._settings.openai_model,
                messages=[
                    {
                        "role": "user",
                        "content": _SCORE_PROMPT.format(
                            name=criterion.get("name", ""),
                            question=criterion.get("question", ""),
                            answer=answer,
                        )
                        + resume_block,
                    }
                ],
                response_format={"type": "json_object"},
                timeout=self._settings.ai_timeout_seconds,
            )
            data = json.loads(resp.choices[0].message.content or "{}")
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
            logger.warning("openai scoring failed, falling back to heuristic: %s", exc)
            return super().score_answer(answer, criterion, resume_text)
