from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.dependencies.auth import get_current_user, require_role
from app.models.user import User, UserRole
from app.models.application import Application
from app.models.candidate import CandidateProfile
from app.models.job import Job
from app.schemas.application import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationDetailResponse,
    ApplicationStageUpdate,
    ApplicationNoteCreate,
    JobApplicantResponse
)
from app.application_service.application_service import (
    create_application,
    get_my_applications,
    withdraw_application
)
from app.application_service.upload_service import get_cv_download_url


router = APIRouter(tags=["Applications"])


def check_job_owner(job: Job, current_user: User):
    if job.posted_by_user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to manage applications for this job"
        )


def get_owned_application(db: Session, application_id: int, current_user: User):
    application = db.query(Application).filter(Application.id == application_id).first()

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    if application.status in ("withdrawn", "hired", "rejected"):
        raise HTTPException(
            status_code=400,
            detail="This application is already in a final stage"
        )

    job = db.query(Job).filter(Job.id == application.job_id).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    check_job_owner(job, current_user)

    return application


# Candidate applies for an employment job
@router.post("/jobs/{job_id}/applications", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def apply_for_job(
    job_id: int,
    application_data: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.candidate))
):
    return create_application(
        db=db,
        current_user=current_user,
        job_id=job_id,
        application_data=application_data
    )


# Candidate views their applications
@router.get("/me/applications", response_model=list[ApplicationResponse])
def view_my_applications(db: Session = Depends(get_db), current_user: User = Depends(require_role(UserRole.candidate))):
    return get_my_applications(db, current_user)


# Candidate withdraws an application
@router.post("/applications/{application_id}/withdraw", response_model=ApplicationResponse)
def withdraw_my_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.candidate))
):
    return withdraw_application(
        db,
        application_id,
        current_user
    )



# Employer views detailed applicants for their employment job
@router.get("/jobs/{job_id}/applications", response_model=list[JobApplicantResponse])
def view_job_applications(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.employer))
):
    job = db.query(Job).filter(Job.id == job_id, Job.opportunity_type == "employment").first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    check_job_owner(job, current_user)

    results = (
        db.query(Application, CandidateProfile, User)
        .join(
            CandidateProfile,
            CandidateProfile.id == Application.candidate_id
        )
        .join(
            User,
            User.id == CandidateProfile.user_id
        )
        .filter(Application.job_id == job_id)
        .order_by(Application.applied_at.desc())
        .all()
    )

    applications = []

    for application, profile, applicant in results:
        applications.append({
            "id": application.id,
            "candidate_id": application.candidate_id,
            "job_id": application.job_id,
            "cover_letter": application.cover_letter,
            "status": application.status,
            "applied_at": application.applied_at,
            "applicant_name": applicant.name,
            "applicant_email": applicant.email,
            "applicant_profile": {
                "headline": profile.headline,
                "years_experience": profile.years_experience,
                "location": profile.location,
                "cv_available": bool(
                    application.cv_path or profile.cv_path
                )
            }
        })

    return applications


# Employer updates application stage
@router.patch("/applications/{application_id}/stage",response_model=ApplicationResponse)
def update_application_stage(
    application_id: int,
    stage_data: ApplicationStageUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.employer))
):
    application = get_owned_application(
        db,
        application_id,
        current_user
    )

    if application.status == ("withdrawn", "hired", "rejected"):
        raise HTTPException(
            status_code=400,
            detail="This application is already in a final stage"
        )

    application.status = stage_data.status

    try:
        db.commit()
        db.refresh(application)
        return application
    except Exception:
        db.rollback()
        raise


# Employer adds a note to an application
@router.post("/applications/{application_id}/notes", response_model=ApplicationDetailResponse)
def add_application_note(
    application_id: int,
    note_data: ApplicationNoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.employer))
):
    application = get_owned_application(
        db,
        application_id,
        current_user
    )

    application.note_for_awarness = note_data.note

    try:
        db.commit()
        db.refresh(application)
        return application
    except Exception:
        db.rollback()
        raise


# Candidate or owning employer accesses an application CV
@router.get("/applications/{application_id}/cv")
def download_application_cv(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_cv_download_url(
        db,
        application_id,
        current_user
    )


# Employer views the application funnel for their job
@router.get("/jobs/{job_id}/funnel")
def get_job_application_funnel(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.employer))
):
    job = db.query(Job).filter(Job.id == job_id,Job.opportunity_type == "employment").first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    check_job_owner(job, current_user)

    results = db.query(Application.status,func.count(Application.id)).filter(Application.job_id == job_id).group_by(
        Application.status
    ).all()

    funnel = {
        "pending": 0,
        "reviewing": 0,
        "shortlisted": 0,
        "interview": 0,
        "offered": 0,
        "rejected": 0,
        "hired": 0,
        "withdrawn": 0
    }

    for stage, count in results:
        if stage in funnel:
            funnel[stage] = count

    return {
        "job_id": job_id,
        "total_applications": sum(funnel.values()),
        "stages": funnel
    }
