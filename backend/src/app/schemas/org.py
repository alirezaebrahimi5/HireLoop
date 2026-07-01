"""Organization, billing, and integration schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    role: str
    created_at: datetime


class PlanOut(BaseModel):
    code: str
    name: str
    price_cents: int
    max_jobs: int
    max_interviews_per_month: int
    features: list[str]


class BillingUsageOut(BaseModel):
    plan_code: str
    plan_name: str
    status: str
    jobs_used: int
    jobs_limit: int
    interviews_used_this_month: int
    interviews_limit: int


class UpgradeIn(BaseModel):
    plan_code: str = Field(pattern="^(pro|enterprise)$")


class CheckoutIn(BaseModel):
    plan_code: str = Field(pattern="^(pro|enterprise)$")


class CheckoutOut(BaseModel):
    mode: str
    checkout_url: str
    session_id: str | None = None


class IntegrationOut(BaseModel):
    provider: str
    status: str
    connected_at: str | None
    oauth_available: bool


class LogoutIn(BaseModel):
    refresh_token: str | None = None
