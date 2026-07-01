"""Analytics dashboard schemas."""

from __future__ import annotations

from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    jobs: int
    interviews: int
    completed: int
    in_progress: int
    avg_score: float | None
    outcomes_recorded: int
    demographics_captured: int
    passports_issued: int
    open_appeals: int
    jobs_with_adverse_impact: int
    avg_validity_correlation: float | None


class RecommendationFunnel(BaseModel):
    advance: int
    review: int
    reject: int


class JobAnalyticsRow(BaseModel):
    job_id: int
    title: str
    vertical: str
    candidate_count: int
    avg_score: float | None
    validity_correlation: float | None
    validity_sufficient: bool
    has_adverse_impact: bool


class AnalyticsOverview(BaseModel):
    ai_provider: str
    ai_mode: str
    summary: AnalyticsSummary
    funnel: RecommendationFunnel
    jobs: list[JobAnalyticsRow]


class RoiMetrics(BaseModel):
    completed_interviews: int
    advanced_candidates: int
    in_progress: int
    advance_rate_pct: float
    estimated_hours_saved: float
    minutes_per_manual_screen: int
    estimated_cost_per_screen_usd: float | None
    headline: str
