"""Organization profile for the current user."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import OrgContext, get_current_org
from app.schemas.org import OrganizationOut

router = APIRouter(prefix="/org", tags=["org"])


@router.get("/me", response_model=OrganizationOut)
async def my_org(org_ctx: OrgContext = Depends(get_current_org)) -> OrganizationOut:
    org = org_ctx.organization
    return OrganizationOut(
        id=org.id,
        name=org.name,
        slug=org.slug,
        role=org_ctx.membership.role,
        created_at=org.created_at,
    )
