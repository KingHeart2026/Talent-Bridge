from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.company import Company
from app.models.user import User, UserRole
from app.models.job import Job, SavedJob
from app.models.application import Application
from app.models.event import ApplicationEvent
from app.models.skill import JobSkill
from app.models.service import Service
from app.dependencies.auth import require_role
from app.services import admin_service
from app.schemas.admin import (
    AdminCreateRequest,
    AdminResponse,
    AdminStatusUpdate,
    CompanyVerification,
    CompanyAdminResponse,
    ServiceModerationRequest,
    ServiceAdminResponse
)


router = APIRouter(
    prefix="/admin",
    tags=["Administration"]
)

# ADMIN ACCOUNT MANAGEMENT
@router.post("/admins", response_model=AdminResponse, status_code=status.HTTP_201_CREATED)
def create_admin(admin_data: AdminCreateRequest, db: Session = Depends(get_db), current_admin: User = Depends(require_role(UserRole.admin))):
    return admin_service.create_admin(db, admin_data)


@router.get("/admins", response_model=list[AdminResponse])
def get_admins(db: Session = Depends(get_db), current_admin: User = Depends(require_role(UserRole.admin))):
    return admin_service.get_all_admins(db)


@router.patch("/admins/{admin_id}/status", response_model=AdminResponse)
def update_admin_status(
    admin_id: int,
    status_data: AdminStatusUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_role(UserRole.admin))
):
    return admin_service.update_admin_status(
        db,
        admin_id,
        status_data.is_active,
        current_admin
    )


# COMPANY MANAGEMENT
@router.get("/companies", response_model=list[CompanyAdminResponse])
def get_all_companies(db: Session = Depends(get_db), admin: User = Depends(require_role(UserRole.admin))):
    companies = (
        db.query(Company)
        .order_by(Company.id.desc())
        .all()
    )

    results = []

    for company in companies:
        results.append({
            "id": company.id,
            "owner_id": company.owner_id,
            "owner_name": company.owner.name,
            "owner_email": company.owner.email,
            "name": company.name,
            "description": company.description,
            "is_verified": company.is_verified,
            "verification_status": company.verification_status,
            "rejection_reason": company.rejection_reason,
            "reviewed_by": company.reviewed_by,
            "reviewed_at": company.reviewed_at
        })

    return results


@router.get("/companies/{company_id}", response_model=CompanyAdminResponse)
def get_company_details(company_id: int, db: Session = Depends(get_db), admin: User = Depends(require_role(UserRole.admin))):
    company = db.query(Company).filter(Company.id == company_id).first()

    if not company:
        raise HTTPException(
            status_code=404,
            detail="Company not found"
        )

    return {
        "id": company.id,
        "owner_id": company.owner_id,
        "owner_name": company.owner.name,
        "owner_email": company.owner.email,
        "name": company.name,
        "description": company.description,
        "is_verified": company.is_verified,
        "verification_status": company.verification_status,
        "rejection_reason": company.rejection_reason,
        "reviewed_by": company.reviewed_by,
        "reviewed_at": company.reviewed_at
    }


@router.patch("/companies/{company_id}", response_model=CompanyAdminResponse)
def review_company(
    company_id: int,
    verification: CompanyVerification,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(UserRole.admin))
):
    company = db.query(Company).filter(Company.id == company_id).first()

    if not company:
        raise HTTPException(
            status_code=404,
            detail="Company not found"
        )

    if (
        verification.verification_status == "rejected"
        and not verification.rejection_reason
    ):
        raise HTTPException(
            status_code=400,
            detail="A rejection reason is required"
        )

    company.verification_status = verification.verification_status
    company.is_verified = verification.verification_status == "approved"
    company.rejection_reason = (
        verification.rejection_reason
        if verification.verification_status == "rejected"
        else None
    )
    company.reviewed_by = admin.id
    company.reviewed_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(company)
    except Exception:
        db.rollback()
        raise

    return {
        "id": company.id,
        "owner_id": company.owner_id,
        "owner_name": company.owner.name,
        "owner_email": company.owner.email,
        "name": company.name,
        "description": company.description,
        "is_verified": company.is_verified,
        "verification_status": company.verification_status,
        "rejection_reason": company.rejection_reason,
        "reviewed_by": company.reviewed_by,
        "reviewed_at": company.reviewed_at
    }


# SERVICE MODERATION
@router.get("/services", response_model=list[ServiceAdminResponse])
def get_all_services_for_review(db: Session = Depends(get_db), admin: User = Depends(require_role(UserRole.admin))):
    services = (
        db.query(Service)
        .order_by(Service.created_at.desc())
        .all()
    )

    results = []

    for service in services:
        owner = db.query(User).filter(User.id == service.owner_id).first()

        results.append({
            "id": service.id,
            "title": service.title,
            "description": service.description,
            "category": service.category,
            "location": service.location,
            "price": service.price,
            "status": service.status,
            "rejection_reason": service.rejection_reason,
            "reviewed_by": service.reviewed_by,
            "reviewed_at": service.reviewed_at,
            "owner_id": service.owner_id,
            "owner_name": owner.name if owner else "Unknown",
            "owner_email": owner.email if owner else "Unknown@example.com",
            "created_at": service.created_at
        })

    return results


@router.get("/services/{service_id}", response_model=ServiceAdminResponse)
def get_service_details_for_review(service_id: int, db: Session = Depends(get_db), admin: User = Depends(require_role(UserRole.admin))):
    service = db.query(Service).filter(Service.id == service_id).first()

    if not service:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    owner = db.query(User).filter(User.id == service.owner_id).first()

    return {
        "id": service.id,
        "title": service.title,
        "description": service.description,
        "category": service.category,
        "location": service.location,
        "price": service.price,
        "status": service.status,
        "rejection_reason": service.rejection_reason,
        "reviewed_by": service.reviewed_by,
        "reviewed_at": service.reviewed_at,
        "owner_id": service.owner_id,
        "owner_name": owner.name if owner else "Unknown",
        "owner_email": owner.email if owner else "Unknown@example.com",
        "created_at": service.created_at
    }


@router.patch("/services/{service_id}/moderation", response_model=ServiceAdminResponse)
def moderate_service(
    service_id: int,
    moderation: ServiceModerationRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(UserRole.admin))
):
    service = db.query(Service).filter(Service.id == service_id).first()

    if not service:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    if moderation.status == "rejected" and not moderation.rejection_reason:
        raise HTTPException(
            status_code=400,
            detail="A rejection reason is required"
        )

    service.status = moderation.status
    service.rejection_reason = (
        moderation.rejection_reason
        if moderation.status == "rejected"
        else None
    )
    service.reviewed_by = admin.id
    service.reviewed_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(service)
    except Exception:
        db.rollback()
        raise

    owner = db.query(User).filter(User.id == service.owner_id).first()

    return {
        "id": service.id,
        "title": service.title,
        "description": service.description,
        "category": service.category,
        "location": service.location,
        "price": service.price,
        "status": service.status,
        "rejection_reason": service.rejection_reason,
        "reviewed_by": service.reviewed_by,
        "reviewed_at": service.reviewed_at,
        "owner_id": service.owner_id,
        "owner_name": owner.name if owner else "Unknown",
        "owner_email": owner.email if owner else "Unknown@example.com",
        "created_at": service.created_at
    }


# ADMIN JOB MANAGEMENT
@router.delete("/jobs/{job_id}")
def admin_delete_job(job_id: int, db: Session = Depends(get_db), admin: User = Depends(require_role(UserRole.admin))):
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    try:
        db.query(ApplicationEvent).filter(
            ApplicationEvent.application_id.in_(
                db.query(Application.id).filter(
                    Application.job_id == job_id
                )
            )
        ).delete(synchronize_session=False)

        db.query(Application).filter(Application.job_id == job_id).delete(synchronize_session=False)

        db.query(SavedJob).filter(SavedJob.job_id == job_id).delete(synchronize_session=False)

        db.query(JobSkill).filter(JobSkill.job_id == job_id).delete(synchronize_session=False)

        db.delete(job)
        db.commit()

        return {
            "message": "Job deleted successfully by administrator",
            "job_id": job_id
        }

    except Exception:
        db.rollback()
        raise


# PLATFORM STATISTICS
@router.get("/stats")
def get_admin_statistics(db: Session = Depends(get_db),admin: User = Depends(require_role(UserRole.admin))):
    total_users = db.query(func.count(User.id)).scalar() or 0

    total_candidates = db.query(func.count(User.id)).filter(User.role == UserRole.candidate).scalar() or 0

    total_employers = db.query(func.count(User.id)).filter(User.role == UserRole.employer).scalar() or 0

    total_companies = db.query(func.count(Company.id)).scalar() or 0

    verified_companies = db.query(func.count(Company.id)).filter(Company.is_verified.is_(True)).scalar() or 0

    pending_companies = db.query(func.count(Company.id)).filter(Company.verification_status == "pending").scalar() or 0

    total_jobs = db.query(func.count(Job.id)).filter(Job.opportunity_type == "employment").scalar() or 0

    open_jobs = db.query(func.count(Job.id)).filter(Job.opportunity_type == "employment",Job.status == "open").scalar() or 0

    total_applications = db.query(func.count(Application.id)).scalar() or 0

    total_services = db.query(func.count(Service.id)).scalar() or 0

    pending_services = db.query(func.count(Service.id)).filter(Service.status == "pending").scalar() or 0

    approved_services = db.query(func.count(Service.id)).filter(Service.status == "approved").scalar() or 0

    return {
        "users": {
            "total": total_users,
            "candidates": total_candidates,
            "employers": total_employers
        },
        "companies": {
            "total": total_companies,
            "verified": verified_companies,
            "pending": pending_companies
        },
        "jobs": {
            "total": total_jobs,
            "open": open_jobs
        },
        "services": {
            "total": total_services,
            "pending": pending_services,
            "approved": approved_services
        },
        "applications": {
            "total": total_applications
        }
    }
