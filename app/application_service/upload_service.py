import os
from uuid import uuid4
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session
from supabase import create_client
from app.models.user import User, UserRole
from app.models.application import Application
from app.models.candidate import CandidateProfile
from app.models.job import Job
from app.models.company import Company


MAX_FILE_SIZE = 2 * 1024 * 1024
SIGNED_URL_EXPIRY = 300


def get_storage():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

    if not url or not key:
        raise HTTPException(
            status_code=503,
            detail="CV storage is not configured"
        )

    return create_client(url, key)


def get_bucket():
    return os.getenv("SUPABASE_CV_BUCKET", "candidate-cvs")


async def upload_cv(db: Session, current_user: User, file: UploadFile):
    if current_user.role != UserRole.candidate:
        raise HTTPException(
            status_code=403,
            detail="Only candidates can upload CVs"
        )

    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Create your candidate profile before uploading a CV"
        )

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    contents = await file.read(MAX_FILE_SIZE + 1)

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Please select a CV file"
        )

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="CV must not exceed 2 MB"
        )

    if not contents.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    storage = get_storage()
    bucket = get_bucket()

    filename = f"{current_user.id}/{uuid4().hex}.pdf"
    old_cv_path = profile.cv_path

    try:
        storage.storage.from_(bucket).upload(
            filename,
            contents,
            file_options={
                "content-type": "application/pdf",
                "upsert": "false"
            }
        )

        profile.cv_path = filename

        db.commit()
        db.refresh(profile)

    except Exception as exc:
        db.rollback()

        try:
            storage.storage.from_(bucket).remove([filename])
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail="CV upload failed"
        ) from exc

    if old_cv_path:
        try:
            storage.storage.from_(bucket).remove([old_cv_path])
        except Exception:
            pass

    return {
        "message": "CV uploaded successfully",
        "filename": filename
    }


def get_cv_download_url(db: Session, application_id: int, current_user: User):
    application = db.query(Application).filter(Application.id == application_id).first()

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    profile = db.query(CandidateProfile).filter(CandidateProfile.id == application.candidate_id).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found"
        )

    is_candidate = (
        current_user.role == UserRole.candidate
        and profile.user_id == current_user.id
    )

    job = db.query(Job).filter(Job.id == application.job_id).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    company = None

    if job.company_id is not None:
        company = db.query(Company).filter(Company.id == job.company_id).first()

    is_employer = (
        current_user.role == UserRole.employer
        and company is not None
        and company.owner_id == current_user.id
    )

    if not (is_candidate or is_employer):
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this CV"
        )

    cv_path = application.cv_path

    if not cv_path:
        raise HTTPException(
            status_code=404,
            detail="No CV was attached to this application"
        )

    storage = get_storage()

    try:
        result = storage.storage.from_(
            get_bucket()
        ).create_signed_url(
            cv_path,
            SIGNED_URL_EXPIRY
        )

        signed_url = (
            result.get("signedURL")
            or result.get("signedUrl")
        )

        if not signed_url:
            raise RuntimeError("Signed URL was not returned")

        return {
            "download_url": signed_url,
            "expires_in": SIGNED_URL_EXPIRY
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate CV download link"
        ) from exc
