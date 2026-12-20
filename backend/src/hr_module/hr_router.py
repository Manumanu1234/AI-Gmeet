import logging
import re
import shutil
import uuid
import asyncio
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import EmailStr
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.hr_module.git_analyse import analyze_github_profile
from src.ai_module.resume_handling import ResumeHandling
from src.ai_module.before_interview import create_interview_plan
from src.auth_module.auth_service import AuthService
from src.auth_module.google_mail import send_gmail_email
from src.db import AfterInterview, CompanyProfile, Event, JobApplication, JobPost
from src.db.dbengine import get_db
from src.hr_module.pydanticmodels import (
    ApplicationResponse,
    ApplicationStatusUpdate,
    CompanyProfileResponse,
    CompanyProfileUpdate,
    EventCreate,
    EventResponse,
    JobCreate,
    JobResponse,
    JobUpdate,
)

router = APIRouter(prefix="/hr", tags=["hr"])
logger = logging.getLogger(__name__)

RESUME_DIRECTORY = Path(__file__).resolve().parent / "resumes"
RESUME_DIRECTORY.mkdir(parents=True, exist_ok=True)
MAX_RESUME_BYTES = 10 * 1024 * 1024
ALLOWED_RESUME_TYPES = {
    "application/pdf": ".pdf",
    "application/msword": ".doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}



def _slug(value: str) -> str:
    result = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return result or "job"


def _owned_job(db: Session, job_id: int, owner_id: int) -> JobPost:
    job = db.query(JobPost).filter(JobPost.id == job_id, JobPost.owner_id == owner_id).first()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job post not found")
    return job


def _job_response(job: JobPost, db: Session) -> JobResponse:
    applicant_count = db.query(func.count(JobApplication.id)).filter(JobApplication.job_post_id == job.id).scalar() or 0
    company = db.query(CompanyProfile).filter(CompanyProfile.owner_id == job.owner_id).first()
    company_payload = None
    if company is not None:
        company_payload = {
            "company_name": company.company_name,
            "company_description": company.company_description,
            "company_website": company.company_website,
            "company_logo_url": company.company_logo_url,
        }
    return JobResponse.model_validate({**{column: getattr(job, column) for column in (
        "id", "public_slug", "title", "department", "location",
        "employment_type", "description", "status", "created_at",
    )}, "applicant_count": applicant_count, "company": company_payload})


@router.get("/company-profile", response_model=CompanyProfileResponse)
def get_company_profile(
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    profile = db.query(CompanyProfile).filter(CompanyProfile.owner_id == owner.id).first()
    if profile is None:
        profile = CompanyProfile(
            owner_id=owner.id,
            company_name="Meetora Hiring",
            company_description=None,
            company_website=None,
            company_logo_url=None,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.put("/company-profile", response_model=CompanyProfileResponse)
def update_company_profile(
    payload: CompanyProfileUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    profile = db.query(CompanyProfile).filter(CompanyProfile.owner_id == owner.id).first()
    if profile is None:
        profile = CompanyProfile(owner_id=owner.id)
        db.add(profile)

    profile.company_name = payload.company_name
    profile.company_description = payload.company_description
    profile.company_website = payload.company_website
    profile.company_logo_url = payload.company_logo_url
    db.commit()
    db.refresh(profile)
    return profile


@router.post("/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    base_slug = _slug(payload.title)
    public_slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"

    job = JobPost(
        public_slug=public_slug,
        owner_id=owner.id,
        title=payload.title,
        department=payload.department,
        location=payload.location,
        employment_type=payload.employment_type,
        description=payload.description,
        status="Open",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return _job_response(job, db)


@router.get("/jobs", response_model=list[JobResponse])
def list_jobs(
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    jobs = db.query(JobPost).filter(JobPost.owner_id == owner.id).order_by(JobPost.created_at.desc()).all()
    return [_job_response(job, db) for job in jobs]


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    return _job_response(_owned_job(db, job_id, owner.id), db)


@router.patch("/jobs/{job_id}", response_model=JobResponse)
def update_job(
    job_id: int,
    payload: JobUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    job = _owned_job(db, job_id, owner.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(job, field if field != "employment_type" else "employment_type", value)
    db.commit()
    db.refresh(job)
    return _job_response(job, db)


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(
    job_id: int,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    job = _owned_job(db, job_id, owner.id)
    db.delete(job)
    db.commit()


@router.get("/jobs/{job_id}/applications", response_model=list[ApplicationResponse])
def list_applications(
    job_id: int,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    _owned_job(db, job_id, owner.id)
    applications = db.query(JobApplication).filter(
        JobApplication.job_post_id == job_id,
    ).order_by(JobApplication.applied_at.desc()).all()
    review_rows = db.query(
        Event.application_id,
        Event.id,
        AfterInterview.status,
        AfterInterview.review,
    ).join(
        AfterInterview,
        AfterInterview.event_id == Event.id,
    ).filter(
        Event.job_post_id == job_id,
    ).order_by(
        Event.starts_at.desc(),
        Event.id.desc(),
    ).all()
    reviews_by_application = {}
    for application_id, event_id, review_status, review in review_rows:
        reviews_by_application.setdefault(application_id, {
            "interview_event_id": event_id,
            "interview_review_status": review_status,
            "interview_review": review,
        })

    responses = []
    for application in applications:
        response = ApplicationResponse.model_validate(application).model_dump()
        response.update(reviews_by_application.get(application.id, {}))
        responses.append(response)
    return responses


@router.patch("/applications/{application_id}/status", response_model=ApplicationResponse)
def update_application_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    application = db.query(JobApplication).join(JobPost).filter(
        JobApplication.id == application_id,
        JobPost.owner_id == owner.id,
    ).first()
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    application.status = payload.status
    db.commit()
    db.refresh(application)
    return application


@router.post("/applications/{application_id}/events", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def schedule_application_interview(
    application_id: int,
    payload: EventCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    result = db.query(JobApplication, JobPost).join(JobPost).filter(
        JobApplication.id == application_id,
        JobPost.owner_id == owner.id,
    ).first()
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    application, job = result

    if payload.starts_at.tzinfo is None or payload.starts_at.utcoffset() is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="starts_at must include a timezone")
    if payload.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Interview time must be in the future")
    try:
        interview_timezone = ZoneInfo(payload.timezone)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unknown timezone") from exc

    meet_link = str(payload.meet_link)
    local_starts_at = payload.starts_at.astimezone(interview_timezone)
    event_title = f"Interview: {application.full_name} - {job.title}"[:255]
    scheduled_event = db.query(Event).filter(
        Event.owner_id == owner.id,
        Event.application_id == application.id,
    ).order_by(Event.starts_at.desc()).first()
    sender_name = owner.name
    subject = f"{'Updated interview invitation' if scheduled_event else 'Interview invitation'}: {job.title}"
    invitation_text = (
        f"We would like to update the time for your interview for the {job.title} role."
        if scheduled_event
        else f"Thank you for applying for the {job.title} role. We would like to invite you to an interview."
    )
    body = (
        f"Hi {application.full_name},\n\n"
        f"{invitation_text}\n\n"
        f"Date and time: {local_starts_at.strftime('%A, %B %d, %Y at %I:%M %p')} ({payload.timezone})\n"
        f"Google Meet: {meet_link}\n\n"
        "Please let us know if this time works for you. We look forward to speaking with you.\n\n"
        f"Best,\n{sender_name}"
    )
    email_heading = "Interview rescheduled" if scheduled_event else "You're invited to interview"
    interview_date = local_starts_at.strftime("%A, %B %d, %Y")
    interview_time = local_starts_at.strftime("%I:%M %p")
    html_body = f"""<!doctype html>
<html lang="en">
    <body style="margin:0;padding:0;background-color:#f1f3f2;font-family:Arial,Helvetica,sans-serif;color:#202522;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#f1f3f2;">
            <tr>
                <td align="center" style="padding:36px 16px;">
                    <table role="presentation" width="600" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:600px;">
                        <tr>
                            <td style="padding:0 0 18px 4px;">
                                <span style="display:inline-block;width:28px;height:28px;line-height:28px;text-align:center;border-radius:7px;background-color:#244d3b;color:#ffffff;font-size:15px;font-weight:bold;">M</span>
                                <span style="padding-left:8px;color:#244d3b;font-size:19px;font-weight:bold;letter-spacing:0.2px;vertical-align:middle;">Meetora</span>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding:34px 38px 38px;background-color:#ffffff;border:1px solid #e1e6e2;border-radius:10px;">
                                <p style="margin:0 0 10px;color:#66806f;font-size:11px;font-weight:bold;letter-spacing:1.2px;text-transform:uppercase;">Candidate interview</p>
                                <h1 style="margin:0 0 20px;color:#202522;font-size:27px;line-height:1.25;font-weight:700;">{email_heading}</h1>
                                <p style="margin:0 0 14px;color:#303833;font-size:15px;line-height:1.65;">Hi {escape(application.full_name)},</p>
                                <p style="margin:0 0 24px;color:#58615b;font-size:14px;line-height:1.7;">{escape(invitation_text)}</p>
                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 24px;background-color:#f5f8f6;border:1px solid #e5ece7;border-radius:7px;">
                                    <tr>
                                        <td style="padding:18px 20px 8px;color:#758078;font-size:11px;font-weight:bold;letter-spacing:0.7px;text-transform:uppercase;">Date</td>
                                    </tr>
                                    <tr>
                                        <td style="padding:0 20px 15px;color:#24352b;font-size:15px;font-weight:bold;">{escape(interview_date)}</td>
                                    </tr>
                                    <tr>
                                        <td style="padding:0 20px 6px;color:#758078;font-size:11px;font-weight:bold;letter-spacing:0.7px;text-transform:uppercase;">Time</td>
                                    </tr>
                                    <tr>
                                        <td style="padding:0 20px 18px;color:#24352b;font-size:14px;">{escape(interview_time)} <span style="color:#758078;">({escape(payload.timezone)})</span></td>
                                    </tr>
                                </table>
                                <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 24px;">
                                    <tr>
                                        <td align="center" style="border-radius:6px;background-color:#244d3b;">
                                            <a href="{escape(meet_link, quote=True)}" style="display:inline-block;padding:13px 22px;border:1px solid #244d3b;border-radius:6px;color:#ffffff;font-size:14px;font-weight:bold;text-decoration:none;">Join Google Meet</a>
                                        </td>
                                    </tr>
                                </table>
                                <p style="margin:0 0 20px;color:#58615b;font-size:13px;line-height:1.7;">Please let us know if this time works for you. We look forward to speaking with you.</p>
                                <p style="margin:0;color:#303833;font-size:13px;line-height:1.7;">Best,<br><strong>{escape(sender_name)}</strong></p>
                            </td>
                        </tr>
                        <tr>
                            <td align="center" style="padding:19px 10px 0;color:#818a84;font-size:11px;line-height:1.6;">Meetora <span style="color:#b4bcb6;">|</span> Thoughtful conversations. Better teams.</td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
</html>"""
    send_gmail_email(owner.google_refresh_token, owner.email, str(application.email), subject, body, html_body)

    event = scheduled_event or Event(
        owner_id=owner.id,
        job_post_id=job.id,
        application_id=application.id,
        title=event_title,
    )
    event.job_post_id = job.id
    event.title = event_title
    event.starts_at = payload.starts_at.astimezone(timezone.utc)
    event.timezone = payload.timezone
    event.meet_link = meet_link
    event.status = "scheduled"
    event.triggered_at = None
    application.status = "Shortlisted"
    db.add(event)
    try:
        db.commit()
        db.refresh(event)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not store scheduled interview")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Email sent, but the interview could not be saved") from exc
    try:
        asyncio.run(create_interview_plan(db, event.id))
    except Exception:
        logger.exception("Interview was scheduled, but its plan could not be generated")
    return event


@router.get("/events", response_model=list[EventResponse])
def list_events(
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    return db.query(Event).filter(Event.owner_id == owner.id).order_by(Event.starts_at.asc()).all()


@router.get("/applications/{application_id}/resume")
def download_application_resume(
    application_id: int,
    request: Request,
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(AuthService),
):
    owner = auth_service.get_current_user(request)
    application = db.query(JobApplication).join(JobPost).filter(
        JobApplication.id == application_id,
        JobPost.owner_id == owner.id,
    ).first()
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    if not application.resume_id or not application.resume_url:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    resume_path = Path(application.resume_url)
    if not resume_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume file not found")
    return FileResponse(resume_path, filename=application.resume_name or resume_path.name)


@router.get("/public/jobs/{public_slug}", response_model=JobResponse)
def get_public_job(public_slug: str, db: Session = Depends(get_db)):
    job = db.query(JobPost).filter(JobPost.public_slug == public_slug).first()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job post not found")
    return _job_response(job, db)


@router.get("/public/jobs/{public_slug}/applications/check")
def check_existing_application(
    public_slug: str,
    email: str | None = None,
    phone: str | None = None,
    db: Session = Depends(get_db),
):
    job = db.query(JobPost).filter(JobPost.public_slug == public_slug).first()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job post not found")

    existing = None
    normalized_email = email.strip().lower() if email else None
    normalized_phone = re.sub(r"\D", "", phone) if phone else None

    if normalized_email:
        existing = db.query(JobApplication).filter(
            JobApplication.job_post_id == job.id,
            func.lower(JobApplication.email) == normalized_email,
        ).first()
    if existing is None and normalized_phone:
        applications = db.query(JobApplication).filter(
            JobApplication.job_post_id == job.id,
            JobApplication.phone.isnot(None),
        ).all()
        existing = next((item for item in applications if re.sub(r"\D", "", item.phone or "") == normalized_phone), None)

    return {"applied": existing is not None}


@router.post("/public/jobs/{public_slug}/applications", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
async def submit_application(
    public_slug: str,
    full_name: str = Form(..., min_length=2, max_length=255),
    email: EmailStr = Form(...),
    phone: str | None = Form(None, max_length=80),
    experience: str = Form(..., min_length=2, max_length=255),
    resume: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    job = db.query(JobPost).filter(JobPost.public_slug == public_slug).first()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job post not found")
    if job.status != "Open":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This job post is not accepting applications")

    normalized_email = str(email).strip().lower()
    normalized_phone = re.sub(r"\D", "", phone) if phone else None
    existing = db.query(JobApplication).filter(
        JobApplication.job_post_id == job.id,
        func.lower(JobApplication.email) == normalized_email,
    ).first()
    if existing is None and normalized_phone:
        applications = db.query(JobApplication).filter(
            JobApplication.job_post_id == job.id,
            JobApplication.phone.isnot(None),
        ).all()
        existing = next((item for item in applications if re.sub(r"\D", "", item.phone or "") == normalized_phone), None)
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You have already applied for this job")

    resume_id = None
    resume_name = None
    resume_url = None
    if resume is not None:
        content_type = resume.content_type or ""
        resume_name = resume.filename or "resume"
        extension = ALLOWED_RESUME_TYPES.get(content_type)
        if extension is None:
            extension = Path(resume_name).suffix.lower()
        if extension not in {".pdf", ".doc", ".docx"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resume must be a PDF, DOC, or DOCX file")

        resume_id = str(uuid.uuid4())
        stored_path = RESUME_DIRECTORY / f"{resume_id}{extension}"
        size = 0
        with stored_path.open("wb") as output:
            while chunk := resume.file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_RESUME_BYTES:
                    stored_path.unlink(missing_ok=True)
                    raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Resume must be 10 MB or smaller")
                output.write(chunk)
        resume_url = str(stored_path)

    analysis = None
    github_analysis = None
    if resume_url:
        analysis = await ResumeHandling().analyze_resume(
            resume_path=resume_url,
            job_title=job.title,
            department=job.department,
            description=job.description,
        )
        if analysis is not None:
            github_url = str(analysis.github_url) if analysis.github_url else None
            leetcode_url = str(analysis.leetcode_url) if analysis.leetcode_url else None
            github_analysis = await asyncio.to_thread(analyze_github_profile, github_url)
        else:
            github_url = None
            leetcode_url = None
    else:
        github_url = None
        leetcode_url = None

    analysis_data = analysis.model_dump(mode="json") if analysis is not None else {}

    application = JobApplication(
        job_post_id=job.id,
        full_name=full_name,
        email=normalized_email,
        phone=phone,
        experience=experience,
        resume_id=resume_id,
        resume_name=resume_name,
        resume_url=resume_url,
        github_url=github_url,
        leetcode_url=leetcode_url,
        role_match_score=analysis_data.get("role_match_score"),
        role_match_summary=analysis_data.get("fit_summary"),
        role_match_strengths=analysis_data.get("strengths"),
        role_match_gaps=analysis_data.get("gaps"),
        github_analysis=github_analysis,
        status="New",
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application
