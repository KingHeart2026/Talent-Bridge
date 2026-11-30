from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.company import Company
from app.models.user import User

def create_company(db: Session, current_user: User, company_data):
    # Only employers can create company profiles.
    if current_user.role != "employer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only employers can create company profiles"
        )

    # One company per employer.
    existing_company = db.query(Company).filter(Company.owner_id == current_user.id).first()

    if existing_company:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have a company profile"
        )

    # Accept only fields employers are allowed to provide.
    data = company_data.model_dump(exclude_unset=True)

    allowed_fields = {"name", "description"}

    company = Company(
        **{
            key: value
            for key, value in data.items()
            if key in allowed_fields
        },
        owner_id=current_user.id,
        is_verified=False
    )

    try:
        db.add(company)
        db.commit()
        db.refresh(company)

        return company

    except Exception:
        db.rollback()
        raise


def get_company(db: Session, current_user: User):
    company = db.query(Company).filter(Company.owner_id == current_user.id).first()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found"
        )

    return company


def get_company_by_id(db: Session, company_id: int):
    company = db.query(Company).filter(Company.id == company_id).first()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )

    return company


def update_company_verification(db: Session, company_id: int, is_verified: bool):
    company = get_company_by_id(db, company_id)

    company.is_verified = is_verified

    try:
        db.commit()
        db.refresh(company)

        return company

    except Exception:
        db.rollback()
        raise
