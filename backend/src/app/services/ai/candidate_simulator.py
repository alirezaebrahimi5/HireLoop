"""Generate plausible candidate answers for autonomous agent runs (offline heuristic)."""

from __future__ import annotations

import random
import re

_OPENERS = [
    "In my previous role I led a cross-functional initiative over three months",
    "Last quarter I owned this exact problem end to end",
    "I recently handled a high-stakes situation where stakeholders were misaligned",
]

_DETAILS = [
    "I mapped the root cause, set weekly checkpoints, and documented decisions in writing.",
    "I broke the work into measurable milestones and tracked progress in a shared dashboard.",
    "I paired with design and ops, ran two pilot cycles, and incorporated feedback quickly.",
]

_OUTCOMES = [
    "We improved the outcome by 40% and reduced repeat incidents by half.",
    "Customer satisfaction rose 18 points and handle time dropped 25%.",
    "Delivery landed two weeks early with zero production regressions.",
]


def _keywords(text: str) -> list[str]:
    words = re.sub(r"[^a-z0-9\s]", " ", text.lower()).split()
    return [w for w in words if len(w) > 3][:6]


def generate_answer(criterion: str | None, question: str | None = None) -> str:
    terms = list(dict.fromkeys(_keywords(criterion or "") + _keywords(question or "")))
    opener = random.choice(_OPENERS)
    detail = random.choice(_DETAILS)
    outcome = random.choice(_OUTCOMES)
    extra = f" Key themes: {', '.join(terms)}." if terms else ""
    return f"{opener}. {detail} {outcome}{extra}"
