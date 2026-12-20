from datetime import datetime
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, EmailStr, Field


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    department: str = Field(min_length=2, max_length=255)
    location: str = Field(min_length=2, max_length=255)
    employment_type: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=10)


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    department: str | None = Field(default=None, min_length=2, max_length=255)
    location: str | None = Field(default=None, min_length=2, max_length=255)
    employment_type: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, min_length=10)
    status: Literal["Open", "Closed"] | None = None


class PublicCompanyProfile(BaseModel):
    company_name: str
    company_description: str | None = None
    company_website: str | None = None
    company_logo_url: str | None = None


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    public_slug: str
    title: str
    department: str
    location: str
    employment_type: str
    description: str
    status: str
    applicant_count: int = 0
    created_at: datetime
    company: PublicCompanyProfile | None = None


class ApplicationCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=80)
    experience: str = Field(min_length=2, max_length=255)
    resume_id: str | None = Field(default=None, max_length=36)
    resume_name: str | None = Field(default=None, max_length=255)
    resume_url: str | None = Field(default=None, max_length=2048)


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_post_id: int
    full_name: str
    email: EmailStr
    phone: str | None
    experience: str
    resume_id: str | None
    resume_name: str | None
    resume_url: str | None
    github_url: str | None
    leetcode_url: str | None
    role_match_score: int | None
    role_match_summary: str | None
    role_match_strengths: list[str] | None
    role_match_gaps: list[str] | None
    github_analysis: dict | None
    interview_event_id: int | None = None
    interview_review_status: str | None = None
    interview_review: dict | None = None
    status: str
    applied_at: datetime


class ApplicationStatusUpdate(BaseModel):
    status: Literal["New", "Reviewing", "Interview", "Shortlisted", "Accepted", "Hired", "Rejected"]


class EventCreate(BaseModel):
    starts_at: datetime
    timezone: str = Field(min_length=1, max_length=100)
    meet_link: AnyHttpUrl = Field(max_length=2048)


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    job_post_id: int
    application_id: int
    title: str
    starts_at: datetime
    timezone: str
    meet_link: AnyHttpUrl
    status: str
    triggered_at: datetime | None
    created_at: datetime


class CompanyProfileUpdate(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    company_description: str | None = Field(default=None, max_length=5000)
    company_website: str | None = Field(default=None, max_length=2048)
    company_logo_url: str | None = Field(default=None, max_length=2048)


class CompanyProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    company_name: str
    company_description: str | None
    company_website: str | None
    company_logo_url: str | None
    created_at: datetime
    updated_at: datetime
