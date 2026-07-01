"""Organization bootstrap on registration."""

from __future__ import annotations

import re
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import PLAN_FREE, STATUS_ACTIVE, Subscription
from app.models.organization import ROLE_OWNER, Organization, OrganizationMember
from app.models.user import User


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return f"{base}-{uuid.uuid4().hex[:6]}"


async def create_org_for_user(
    session: AsyncSession, user: User, org_name: str | None = None
) -> Organization:
    name = org_name or f"{user.name}'s Team"
    org = Organization(name=name, slug=_slugify(name))
    session.add(org)
    await session.flush()
    session.add(OrganizationMember(organization_id=org.id, user_id=user.id, role=ROLE_OWNER))
    session.add(
        Subscription(organization_id=org.id, plan_code=PLAN_FREE, status=STATUS_ACTIVE)
    )
    await session.flush()
    return org
