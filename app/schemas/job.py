from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.schemas.preferences import UserPreference


class Job(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")
    id: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    location: str = Field(default="Unspecified", max_length=200)
    remote: bool = False
    description: str = ""
    employment_type: str = "full-time"
    skills: list[str] = Field(default_factory=list)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    apply_url: HttpUrl | None = None
    posted_at: datetime | None = None
    source: str = "manual"
    industry: str | None = None
    experience_level: str | None = None
    score: float | None = Field(default=None, ge=0, le=1)
    match_reasons: list[str] = Field(default_factory=list)


class JobIngestRequest(BaseModel):
    jobs: list[Job] = Field(min_length=1, max_length=500)


class SearchRequest(BaseModel):
    query: str = Field(default="", max_length=300)
    locations: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    remote_only: bool = False
    limit: int = Field(default=10, ge=1, le=50)


class RecommendationRequest(BaseModel):
    preferences: UserPreference
    limit: int = Field(default=10, ge=1, le=50)


class ExplainRequest(BaseModel):
    preferences: UserPreference


class ScoreBreakdown(BaseModel):
    title: float = 0
    skills: float = 0
    location: float = 0
    remote: float = 0
    salary: float = 0
    query: float = 0
    employment_type: float = 0


class MatchExplanation(BaseModel):
    job_id: str
    score: float
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    breakdown: ScoreBreakdown
    grounded_in_job_data: bool = True


class JobListResponse(BaseModel):
    jobs: list[Job]
    total_considered: int
    source: str = "career_match_engine"


class IngestResponse(BaseModel):
    created: int
    updated: int
    rejected: list[dict[str, Any]] = Field(default_factory=list)
