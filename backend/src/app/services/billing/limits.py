"""Enforce plan limits before creating jobs or interviews."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import Subscription
from app.models.interview import Interview
from app.models.job import Job
from app.services.billing.plans import get_plan


class PlanLimitError(Exception):
    def __init__(self, message: str, limit: str):
        super().__init__(message)
        self.limit = limit


async def _subscription(session: AsyncSession, org_id: int) -> Subscription:
    sub = await session.scalar(
        select(Subscription).where(Subscription.organization_id == org_id)
    )
    if sub is None:
        raise PlanLimitError("No subscription found for organization.", "subscription")
    return sub


async def check_can_create_job(session: AsyncSession, org_id: int) -> None:
    sub = await _subscription(session, org_id)
    plan = get_plan(sub.plan_code)
    count = await session.scalar(
        select(func.count()).select_from(Job).where(Job.organization_id == org_id)
    )
    if (count or 0) >= plan.max_jobs:
        raise PlanLimitError(
            f"Job limit reached ({plan.max_jobs} on {plan.name}). Upgrade to add more.",
            "max_jobs",
        )


async def check_can_start_interview(session: AsyncSession, org_id: int) -> None:
    sub = await _subscription(session, org_id)
    plan = get_plan(sub.plan_code)
    now = datetime.now(UTC)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    count = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .join(Job, Interview.job_id == Job.id)
        .where(Job.organization_id == org_id, Interview.created_at >= month_start)
    )
    if (count or 0) >= plan.max_interviews_per_month:
        raise PlanLimitError(
            f"Monthly interview limit reached ({plan.max_interviews_per_month} on {plan.name}).",
            "max_interviews_per_month",
        )


async def usage_summary(session: AsyncSession, org_id: int) -> dict:
    sub = await _subscription(session, org_id)
    plan = get_plan(sub.plan_code)
    job_count = await session.scalar(
        select(func.count()).select_from(Job).where(Job.organization_id == org_id)
    )
    now = datetime.now(UTC)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    interview_count = await session.scalar(
        select(func.count())
        .select_from(Interview)
        .join(Job, Interview.job_id == Job.id)
        .where(Job.organization_id == org_id, Interview.created_at >= month_start)
    )
    return {
        "plan_code": sub.plan_code,
        "plan_name": plan.name,
        "status": sub.status,
        "jobs_used": job_count or 0,
        "jobs_limit": plan.max_jobs,
        "interviews_used_this_month": interview_count or 0,
        "interviews_limit": plan.max_interviews_per_month,
    }
