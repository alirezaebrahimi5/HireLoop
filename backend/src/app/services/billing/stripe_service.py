"""Stripe Checkout + webhook handling (httpx — no stripe SDK required)."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db.base import utcnow
from app.models.billing import PLAN_ENTERPRISE, PLAN_PRO, STATUS_ACTIVE, STATUS_PAST_DUE, Subscription
from app.services.billing.plans import get_plan

logger = get_logger(__name__)

STRIPE_API = "https://api.stripe.com/v1"


def _price_id(plan_code: str, settings: Settings) -> str | None:
    if plan_code == PLAN_PRO:
        return settings.stripe_price_pro
    if plan_code == PLAN_ENTERPRISE:
        return settings.stripe_price_enterprise
    return None


async def create_checkout_session(
    session: AsyncSession,
    *,
    org_id: int,
    org_name: str,
    plan_code: str,
    customer_email: str,
    settings: Settings | None = None,
) -> dict[str, Any]:
    settings = settings or get_settings()
    plan = get_plan(plan_code)
    if plan.code not in (PLAN_PRO, PLAN_ENTERPRISE):
        raise ValueError("Invalid plan for checkout")

    if not settings.stripe_secret_key:
        sub = await session.scalar(
            select(Subscription).where(Subscription.organization_id == org_id)
        )
        if sub:
            sub.plan_code = plan.code
            sub.external_id = f"mock-stripe-{org_id}-{plan.code}"
            sub.status = STATUS_ACTIVE
            await session.commit()
        return {
            "mode": "mock",
            "checkout_url": f"{settings.public_base_url.rstrip('/')}/billing?upgraded={plan.code}",
        }

    price = _price_id(plan_code, settings)
    if not price:
        raise ValueError("Stripe price id not configured for plan")

    success = f"{settings.public_base_url.rstrip('/')}/billing?session_id={{CHECKOUT_SESSION_ID}}"
    cancel = f"{settings.public_base_url.rstrip('/')}/billing?canceled=1"

    data = {
        "mode": "subscription",
        "success_url": success,
        "cancel_url": cancel,
        "customer_email": customer_email,
        "client_reference_id": str(org_id),
        "metadata[org_id]": str(org_id),
        "metadata[plan_code]": plan_code,
        "line_items[0][price]": price,
        "line_items[0][quantity]": "1",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{STRIPE_API}/checkout/sessions",
            data=data,
            auth=(settings.stripe_secret_key, ""),
        )
    if resp.status_code >= 400:
        logger.error("stripe.checkout_failed %s", resp.text)
        raise RuntimeError("Could not create Stripe checkout session")
    body = resp.json()
    return {"mode": "stripe", "checkout_url": body["url"], "session_id": body["id"]}


async def apply_plan_to_org(
    session: AsyncSession, org_id: int, plan_code: str, external_id: str
) -> None:
    sub = await session.scalar(select(Subscription).where(Subscription.organization_id == org_id))
    if sub is None:
        return
    sub.plan_code = plan_code
    sub.external_id = external_id
    sub.status = STATUS_ACTIVE
    sub.current_period_end = None
    await session.commit()
    logger.info("billing.upgraded org=%s plan=%s", org_id, plan_code)


def verify_stripe_signature(payload: bytes, sig_header: str, secret: str) -> bool:
    if not sig_header or not secret:
        return False
    parts = dict(p.split("=", 1) for p in sig_header.split(",") if "=" in p)
    timestamp = parts.get("t")
    v1 = parts.get("v1")
    if not timestamp or not v1:
        return False
    signed = f"{timestamp}.{payload.decode()}".encode()
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v1)


async def handle_stripe_webhook(
    session: AsyncSession, payload: bytes, sig_header: str
) -> dict[str, str]:
    settings = get_settings()
    if settings.stripe_webhook_secret and not verify_stripe_signature(
        payload, sig_header, settings.stripe_webhook_secret
    ):
        raise ValueError("Invalid signature")

    event = json.loads(payload)
    etype = event.get("type", "")
    obj = event.get("data", {}).get("object", {})

    if etype == "checkout.session.completed":
        org_id = int(obj.get("metadata", {}).get("org_id") or obj.get("client_reference_id") or 0)
        plan_code = obj.get("metadata", {}).get("plan_code") or PLAN_PRO
        sub_id = obj.get("subscription") or obj.get("id")
        if org_id:
            await apply_plan_to_org(session, org_id, plan_code, str(sub_id))

    elif etype in ("customer.subscription.updated", "customer.subscription.deleted"):
        meta = obj.get("metadata", {})
        org_id = int(meta.get("org_id") or 0)
        if org_id:
            sub = await session.scalar(
                select(Subscription).where(Subscription.organization_id == org_id)
            )
            if sub:
                sub.status = STATUS_ACTIVE if obj.get("status") == "active" else STATUS_PAST_DUE
                await session.commit()

    return {"status": "ok"}
