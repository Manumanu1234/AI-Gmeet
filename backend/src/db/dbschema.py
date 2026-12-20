from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.sql import func

from .dbengine import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    google_id = Column(String(255), unique=True, index=True, nullable=False)
    email = Column(String(320), unique=True, index=True, nullable=False)
    email_verified = Column(Boolean, nullable=False, default=False)
    google_login = Column(Boolean, nullable=False, default=True)
    name = Column(String(255), nullable=False)
    profile_picture = Column(String(2048), nullable=True)
    google_refresh_token = Column(Text, nullable=True)


class JobPost(Base):
    __tablename__ = "job_posts"

    id = Column(Integer, primary_key=True, index=True)
    public_slug = Column(String(80), unique=True, index=True, nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    department = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    employment_type = Column(String(80), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="Open")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(Integer, primary_key=True, index=True)
    job_post_id = Column(Integer, ForeignKey("job_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    email = Column(String(320), nullable=False)
    phone = Column(String(80), nullable=True)
    experience = Column(String(255), nullable=False)
    resume_id = Column(String(36), nullable=True, index=True)
    resume_name = Column(String(255), nullable=True)
    resume_url = Column(String(2048), nullable=True)
    github_url = Column(String(2048), nullable=True)
    leetcode_url = Column(String(2048), nullable=True)
    role_match_score = Column(Integer, nullable=True)
    role_match_summary = Column(Text, nullable=True)
    role_match_strengths = Column(JSON, nullable=True)
    role_match_gaps = Column(JSON, nullable=True)
    github_analysis = Column(JSON, nullable=True)
    status = Column(String(30), nullable=False, default="New")
    applied_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_post_id = Column(Integer, ForeignKey("job_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    application_id = Column(Integer, ForeignKey("job_applications.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    starts_at = Column(DateTime(timezone=True), nullable=False, index=True)
    timezone = Column(String(100), nullable=False)
    meet_link = Column(String(2048), nullable=False)
    status = Column(String(30), nullable=False, default="scheduled", server_default="scheduled")
    triggered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class InterviewPlan(Base):
    __tablename__ = "interview_plans"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    status = Column(String(30), nullable=False, default="pending", server_default="pending")
    job_requirements = Column(JSON, nullable=False, default=list)
    questions = Column(JSON, nullable=False, default=list)
    resume_summary = Column(Text, nullable=True)
    personal_details = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class AfterInterview(Base):
    __tablename__ = "after_interview_table"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    status = Column(String(30), nullable=False, default="pending", server_default="pending")
    interview_data = Column(JSON, nullable=False, default=dict)
    review = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class CompanyProfile(Base):
    __tablename__ = "company_profiles"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    company_name = Column(String(255), nullable=False)
    company_description = Column(Text, nullable=True)
    company_website = Column(String(2048), nullable=True)
    company_logo_url = Column(String(2048), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
