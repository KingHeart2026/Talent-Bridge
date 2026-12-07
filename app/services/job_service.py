from sqlalchemy.orm import Session
from sqlalchemy import or_
from fastapi import HTTPException, status
from app.models.job import Job, SavedJob
from app.models.application import Application
from app.models.company import Company
from app.models.user import User, UserRole
from app.models.candidate import CandidateProfile
from app.models.skill import JobSkill
from app.schemas.job import JobCreate, JobUpdate
from app.dependencies.permissions import check_verified_company


def create_job(db: Session, data: JobCreate, current_user: User):
    company = db.query(Company).filter(Company.owner_id == current_user.id).first()

    if not company:
        raise HTTPException(
            status_code=404,
            detail="Create your company profile before posting a job"
        )

    check_verified_company(company)

    if (
        data.salary_min is not None
        and data.salary_max is not None
        and data.salary_min > data.salary_max
    ):
        raise HTTPException(
            status_code=400,
            detail="Minimum salary cannot be greater than maximum salary"
        )

    job = Job(
        **data.model_dump(),
        company_id=company.id,
        posted_by_user_id=current_user.id,
        opportunity_type="employment"
    )

    try:
        db.add(job)
        db.commit()
        db.refresh(job)
        return job
    except Exception:
        db.rollback()
        raise


def get_all_jobs(
    db: Session,
    q: str | None = None,
    location: str | None = None,
    employment_type: str | None = None,
    is_remote: bool | None = None,
    skip: int = 0,
    limit: int = 20
):
    query = db.query(Job).filter(Job.status == "open", Job.opportunity_type == "employment")

    if q:
        search = f"%{q}%"
        query = query.filter(
            or_(
                Job.title.ilike(search),
                Job.description.ilike(search)
            )
        )

    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))

    if employment_type:
        query = query.filter(
            Job.employment_type == employment_type
        )

    if is_remote is not None:
        query = query.filter(Job.is_remote == is_remote)

    return query.order_by(Job.created_at.desc()).offset(skip).limit(limit).all()


def get_job(db: Session, job_id: int):
    return db.query(Job).filter(Job.id == job_id, Job.opportunity_type == "employment", Job.status == "open").first()


def update_job(db: Session, job: Job, data: JobUpdate):
    update_data = data.model_dump(exclude_unset=True)

    new_min = update_data.get("salary_min", job.salary_min)
    new_max = update_data.get("salary_max", job.salary_max)

    if (
        new_min is not None
        and new_max is not None
        and new_min > new_max
    ):
        raise HTTPException(
            status_code=400,
            detail="Minimum salary cannot be greater than maximum salary"
        )

    if "status" in update_data and update_data["status"] not in (
        "open",
        "closed"
    ):
        raise HTTPException(
            status_code=400,
            detail="Job status must be open or closed"
        )

    for key, value in update_data.items():
        setattr(job, key, value)

    try:
        db.commit()
        db.refresh(job)
        return job
    except Exception:
        db.rollback()
        raise


def delete_job(db: Session, job: Job):
    existing_application = db.query(Application).filter(Application.job_id == job.id).first()

    if existing_application:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This job has applications and cannot be deleted. Close the job instead."
        )

    try:
        db.query(SavedJob).filter(SavedJob.job_id == job.id).delete(synchronize_session=False)

        db.query(JobSkill).filter(JobSkill.job_id == job.id).delete(synchronize_session=False)

        db.delete(job)
        db.commit()

    except Exception:
        db.rollback()
        raise


def get_candidate_profile(db: Session, current_user: User):
    if current_user.role != UserRole.candidate:
        raise HTTPException(
            status_code=403,
            detail="Only candidates can manage saved jobs"
        )

    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found"
        )

    return profile


def save_job(db: Session, job_id: int, current_user: User):
    profile = get_candidate_profile(db, current_user)

    job = db.query(Job).filter(
        Job.id == job_id,
        Job.opportunity_type == "employment",
        Job.status == "open"
    ).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Open employment job not found"
        )

    existing = db.query(SavedJob).filter(
        SavedJob.candidate_id == profile.id,
        SavedJob.job_id == job.id
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="You have already saved this job"
        )

    saved_job = SavedJob(
        candidate_id=profile.id,
        job_id=job.id
    )

    try:
        db.add(saved_job)
        db.commit()
        db.refresh(saved_job)

        return {
            "message": "Job saved successfully",
            "job_id": job.id
        }

    except Exception:
        db.rollback()
        raise


def remove_saved_job(db: Session, job_id: int, current_user: User):
    profile = get_candidate_profile(db, current_user)

    saved_job = db.query(SavedJob).filter(
        SavedJob.candidate_id == profile.id,
        SavedJob.job_id == job_id
    ).first()

    if not saved_job:
        raise HTTPException(
            status_code=404,
            detail="Saved job not found"
        )

    try:
        db.delete(saved_job)
        db.commit()

        return {
            "message": "Saved job removed successfully",
            "job_id": job_id
        }

    except Exception:
        db.rollback()
        raise


def get_my_saved_jobs(db: Session, current_user: User):
    profile = get_candidate_profile(db, current_user)

    return db.query(Job).join(SavedJob,SavedJob.job_id == Job.id).filter(SavedJob.candidate_id == profile.id, Job.opportunity_type == "employment").order_by(
        SavedJob.saved_at.desc()
    ).all()
