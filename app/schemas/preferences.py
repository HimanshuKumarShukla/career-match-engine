from enum import StrEnum

from pydantic import BaseModel, Field


class RemotePreference(StrEnum):
    ANY = "any"
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"


class UserPreference(BaseModel):
    target_roles: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)
    employment_types: list[str] = Field(default_factory=list)
    remote_preference: RemotePreference = RemotePreference.ANY
    experience_level: str | None = None
    minimum_salary: int | None = Field(default=None, ge=0)
