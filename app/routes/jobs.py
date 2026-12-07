from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.job import JobCreate, JobUpdate, JobResponse
from app.services import job_service
from app.dependencies.auth import require_role
from app.dependencies.permissions import check_job_owner


router = APIRouter(tags=["Jobs"])


# Create a new employment job
@router.post("/jobs",response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    data: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.employer))
):
    return job_service.create_job(db, data, current_user)


# Get all open jobs with search, filters and pagination
@router.get("/jobs",response_model=list[JobResponse])
def get_jobs(
    q: str | None = None,
    location: str | None = None,
    employment_type: str | None = None,
    is_remote: bool | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return job_service.get_all_jobs(
        db=db,
        q=q,
        location=location,
        employment_type=employment_type,
        is_remote=is_remote,
        skip=skip,
        limit=limit
    )


# Get one employment job
@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = job_service.get_job(db, job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return job


# Update an employer's own job
@router.patch("/jobs/{job_id}", response_model=JobResponse)
def update_job(
    job_id: int,
    data: JobUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.employer))
):
    job = job_service.get_job(db, job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    check_job_owner(job, current_user)

    return job_service.update_job(db, job, data)


# Delete an employer's own job
@router.delete("/jobs/{job_id}")
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.employer))
):
    job = job_service.get_job(db, job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    check_job_owner(job, current_user)

    job_service.delete_job(db, job)

    return {"message": "Job deleted successfully"}


# Candidate saves a job
@router.post("/jobs/{job_id}/save", status_code=status.HTTP_201_CREATED)
def save_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.candidate))
):
    return job_service.save_job(db, job_id, current_user)


# Candidate removes a saved job
@router.delete("/jobs/{job_id}/save")
def remove_saved_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.candidate))
):
    return job_service.remove_saved_job(db, job_id, current_user)


# Candidate views all saved jobs
@router.get("/me/saved-jobs", response_model=list[JobResponse])
def get_my_saved_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.candidate))
):
    return job_service.get_my_saved_jobs(db, current_user)
