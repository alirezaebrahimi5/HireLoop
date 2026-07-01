"""Plan definitions and mock upgrade logic."""

from __future__ import annotations

from dataclasses import dataclass

from app.models.billing import PLAN_ENTERPRISE, PLAN_FREE, PLAN_PRO


@dataclass(frozen=True)
class Plan:
    code: str
    name: str
    price_cents: int
    max_jobs: int
    max_interviews_per_month: int
    features: tuple[str, ...]


PLANS: dict[str, Plan] = {
    PLAN_FREE: Plan(
        code=PLAN_FREE,
        name="Free",
        price_cents=0,
        max_jobs=3,
        max_interviews_per_month=50,
        features=("Structured AI screening", "Compliance baseline", "3 jobs"),
    ),
    PLAN_PRO: Plan(
        code=PLAN_PRO,
        name="Pro",
        price_cents=9900,
        max_jobs=25,
        max_interviews_per_month=500,
        features=(
            "Everything in Free",
            "Adverse-impact + validity analytics",
            "Interview Passport",
            "Calendar + ATS integrations",
        ),
    ),
    PLAN_ENTERPRISE: Plan(
        code=PLAN_ENTERPRISE,
        name="Enterprise",
        price_cents=49900,
        max_jobs=9999,
        max_interviews_per_month=99999,
        features=("Everything in Pro", "SSO", "Dedicated support", "Custom SLAs"),
    ),
}


def get_plan(code: str) -> Plan:
    return PLANS.get(code, PLANS[PLAN_FREE])
