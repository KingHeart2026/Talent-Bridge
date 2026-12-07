from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.company import Company
from app.models.user import UserRole
from app.schemas.company import CompanyCreate, CompanyResponse
from app.dependencies.auth import get_current_user

router = APIRouter(
    prefix="/companies",
    tags=["Companies"]
)

@router.post("/me", response_model=CompanyResponse, status_code=status.HTTP_201_CREATED)
def create_company(company_data: CompanyCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):

    if current_user.role != UserRole.employer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only employers can create companies"
        )

    existing_company = db.query(Company).filter(Company.owner_id == current_user.id).first()

    if existing_company:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have a company"
        )

    company = Company(
        owner_id=current_user.id,
        name=company_data.name,
        description=company_data.description,
        is_verified=False
    )

    try:
        db.add(company)
        db.commit()
        db.refresh(company)
    except Exception:
        db.rollback()
        raise

    return company


@router.get("/me", response_model=CompanyResponse)
def get_my_company(db: Session = Depends(get_db), current_user=Depends(get_current_user)):

    if current_user.role != UserRole.employer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only employers can view company profiles"
        )

    company = db.query(Company).filter(Company.owner_id == current_user.id).first()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )

    return company