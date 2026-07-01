"""Adverse-impact (4/5ths rule) analysis.

This is the ONLY module that reads candidate demographics. It computes aggregate
selection rates per group and never exposes individual records or feeds the scorer.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.compliance import CandidateDemographic
from app.models.interview import REC_ADVANCE, Interview

SMALL_SAMPLE = 5
FOUR_FIFTHS = 0.8


@dataclass
class GroupResult:
    group: str
    total: int
    advanced: int
    selection_rate: float
    impact_ratio: float | None
    adverse: bool
    low_confidence: bool


@dataclass
class AttributeResult:
    attribute: str
    groups: list[dict]
    reference_group: str | None
    has_adverse_impact: bool


async def analyze_job(session: AsyncSession, job_id: int) -> dict:
    rows = list(
        await session.execute(
            select(
                Interview.recommendation,
                Interview.final_decision,
                CandidateDemographic.attributes,
            )
            .join(CandidateDemographic, CandidateDemographic.interview_id == Interview.id)
            .where(Interview.job_id == job_id, CandidateDemographic.consent.is_(True))
        )
    )

    # attribute -> group -> [total, advanced]
    tally: dict[str, dict[str, list[int]]] = {}
    for recommendation, final_decision, attributes in rows:
        selected = final_decision == "advanced" or (
            final_decision is None and recommendation == REC_ADVANCE
        )
        for attr, group in (attributes or {}).items():
            group = str(group)
            bucket = tally.setdefault(attr, {}).setdefault(group, [0, 0])
            bucket[0] += 1
            if selected:
                bucket[1] += 1

    attributes_out: list[dict] = []
    for attr, groups in tally.items():
        computed = {
            g: (total, advanced, (advanced / total if total else 0.0))
            for g, (total, advanced) in groups.items()
        }
        max_rate = max((rate for _, _, rate in computed.values()), default=0.0)
        reference = next(
            (g for g, (_, _, rate) in computed.items() if rate == max_rate and max_rate > 0),
            None,
        )
        group_results: list[GroupResult] = []
        adverse_any = False
        for g, (total, advanced, rate) in sorted(computed.items()):
            ratio = (rate / max_rate) if max_rate > 0 else None
            adverse = ratio is not None and ratio < FOUR_FIFTHS
            adverse_any = adverse_any or adverse
            group_results.append(
                GroupResult(
                    group=g,
                    total=total,
                    advanced=advanced,
                    selection_rate=round(rate, 3),
                    impact_ratio=round(ratio, 3) if ratio is not None else None,
                    adverse=adverse,
                    low_confidence=total < SMALL_SAMPLE,
                )
            )
        attributes_out.append(
            asdict(
                AttributeResult(
                    attribute=attr,
                    groups=[asdict(gr) for gr in group_results],
                    reference_group=reference,
                    has_adverse_impact=adverse_any,
                )
            )
        )

    return {
        "job_id": job_id,
        "sample_size": len(rows),
        "rule": "Four-fifths (80%) rule; impact ratio < 0.8 is flagged adverse.",
        "attributes": attributes_out,
    }
