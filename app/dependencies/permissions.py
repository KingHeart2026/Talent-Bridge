from fastapi import HTTPException, status
from app.models.user import User
from app.models.job import Job
from app.models.company import Company


def check_job_owner(job: Job, current_user: User):

    if job.posted_by_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot manage another user's job"
        )

    return True


def check_company_owner(company: Company, current_user: User):

    if company.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot manage another user's company"
        )

    return True


def check_verified_company(company: Company):

    if not company.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your company must be verified before posting jobs"
        )

    return True
