"""Job + rubric schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RubricCriterion(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    weight: float = Field(gt=0, le=10, description="Relative weight of this criterion.")
    question: str = Field(min_length=1, max_length=1000)
    skill_type: str | None = Field(
        default=None,
        pattern="^(technical|soft)$",
        description="Skill bucket for separate technical vs soft scoring.",
    )


class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10_000)
    vertical: str = Field(default="general", max_length=100)
    rubric: list[RubricCriterion] = Field(min_length=1, max_length=15)
    threshold: float = Field(default=65.0, ge=0, le=100)

    @field_validator("rubric")
    @classmethod
    def unique_criteria(cls, v: list[RubricCriterion]) -> list[RubricCriterion]:
        names = [c.name.strip().lower() for c in v]
        if len(names) != len(set(names)):
            raise ValueError("Rubric criteria names must be unique.")
        return v


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    vertical: str
    rubric: list[RubricCriterion]
    threshold: float
    created_at: datetime


class JobSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    vertical: str
    threshold: float
    created_at: datetime
    candidate_count: int = 0


class JobTemplateSummary(BaseModel):
    id: str
    title: str
    vertical: str
    threshold: float
    description: str
    criteria_count: int


class JobTemplateDetail(JobTemplateSummary):
    rubric: list[RubricCriterion]
