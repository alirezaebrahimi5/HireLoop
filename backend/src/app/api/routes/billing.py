"""Billing plans, usage, Stripe checkout, and mock upgrades."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import OrgContext, db_session, get_current_org, get_current_user
from app.models.billing import PLAN_FREE, Subscription
from app.models.user import User
from app.schemas.org import BillingUsageOut, CheckoutIn, CheckoutOut, PlanOut, UpgradeIn
from app.services.billing.limits import usage_summary
from app.services.billing.plans import PLANS, get_plan
from app.services.billing.stripe_service import create_checkout_session, handle_stripe_webhook

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/plans", response_model=list[PlanOut])
async def list_plans() -> list[PlanOut]:
    return [
        PlanOut(
            code=p.code,
            name=p.name,
            price_cents=p.price_cents,
            max_jobs=p.max_jobs,
            max_interviews_per_month=p.max_interviews_per_month,
            features=list(p.features),
        )
        for p in PLANS.values()
    ]


@router.get("/usage", response_model=BillingUsageOut)
async def billing_usage(
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> BillingUsageOut:
    summary = await usage_summary(session, org_ctx.organization.id)
    return BillingUsageOut(**summary)


@router.post("/checkout", response_model=CheckoutOut)
async def checkout(
    payload: CheckoutIn,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
    user: User = Depends(get_current_user),
) -> CheckoutOut:
    try:
        result = await create_checkout_session(
            session,
            org_id=org_ctx.organization.id,
            org_name=org_ctx.organization.name,
            plan_code=payload.plan_code,
            customer_email=user.email,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return CheckoutOut(**result)


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    session: AsyncSession = Depends(db_session),
) -> dict[str, str]:
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        return await handle_stripe_webhook(session, payload, sig)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/upgrade", response_model=BillingUsageOut)
async def upgrade_plan(
    payload: UpgradeIn,
    session: AsyncSession = Depends(db_session),
    org_ctx: OrgContext = Depends(get_current_org),
) -> BillingUsageOut:
    plan = get_plan(payload.plan_code)
    if plan.code == PLAN_FREE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid plan")
    sub = await session.scalar(
        select(Subscription).where(Subscription.organization_id == org_ctx.organization.id)
    )
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No subscription")
    sub.plan_code = plan.code
    sub.external_id = f"mock-sub-{org_ctx.organization.id}-{plan.code}"
    await session.commit()
    summary = await usage_summary(session, org_ctx.organization.id)
    return BillingUsageOut(**summary)
