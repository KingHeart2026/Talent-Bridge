from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.application import Application
from app.models.candidate import CandidateProfile
from app.models.job import Job
from app.models.user import User, UserRole


def create_application(db: Session, current_user: User, job_id: int, application_data):
    if current_user.role != UserRole.candidate:
        raise HTTPException(
            status_code=403,
            detail="Only candidates can apply for jobs"
        )

    candidate_profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()

    if not candidate_profile:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found"
        )

    job = db.query(Job).filter(Job.id == job_id, Job.opportunity_type == "employment").first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Employment job not found"
        )

    if job.status != "open":
        raise HTTPException(
            status_code=400,
            detail="This job is no longer open"
        )

    if job.posted_by_user_id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot apply for your own job"
        )

    existing_application = db.query(Application).filter(
        Application.candidate_id == candidate_profile.id,
        Application.job_id == job.id
    ).first()

    if existing_application:
        raise HTTPException(
            status_code=409,
            detail="You have already applied for this job"
        )

    application = Application(
        candidate_id=candidate_profile.id,
        job_id=job.id,
        cover_letter=application_data.cover_letter,
        cv_path=candidate_profile.cv_path,
        status="pending"
    )

    try:
        db.add(application)
        db.commit()
        db.refresh(application)
        return application

    except Exception:
        db.rollback()
        raise


def get_my_applications(db: Session, current_user: User):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found"
        )

    return db.query(Application).filter(
        Application.candidate_id == profile.id
    ).order_by(Application.applied_at.desc()).all()


def withdraw_application(db: Session, application_id: int, current_user: User):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found"
        )

    application = db.query(Application).filter(
        Application.id == application_id,
        Application.candidate_id == profile.id
    ).first()

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    if application.status in ("withdrawn", "rejected", "hired"):
        raise HTTPException(
            status_code=400,
            detail="This application can no longer be withdrawn"
        )

    application.status = "withdrawn"

    try:
        db.commit()
        db.refresh(application)
        return application
    except Exception:
        db.rollback()
        raise
