import re
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import EmailStr
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.auth_module.auth_service import AuthService
from src.db import CompanyProfile, JobApplication, JobPost
from src.db.dbengine import get_db
from src.hr_module.pydanticmodels import (
    ApplicationResponse,
    ApplicationStatusUpdate,
    CompanyProfileResponse,
    CompanyProfileUpdate,
    JobCreate,
    JobResponse,
    JobUpdate,
)

router = APIRouter(prefix="/hr", tags=["hr"])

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
    return db.query(JobApplication).filter(JobApplication.job_post_id == job_id).order_by(JobApplication.applied_at.desc()).all()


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

    application = JobApplication(
        job_post_id=job.id,
        full_name=full_name,
        email=normalized_email,
        phone=phone,
        experience=experience,
        resume_id=resume_id,
        resume_name=resume_name,
        resume_url=resume_url,
        status="New",
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application
