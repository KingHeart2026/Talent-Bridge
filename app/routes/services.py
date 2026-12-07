from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.service import ServiceApplication
from app.models.user import User, UserRole
from app.models.candidate import CandidateProfile
from app.schemas.service import (
    ServiceCreate,
    ServiceUpdate,
    ServiceResponse,
    ServiceApplicationCreate,
    ServiceApplicationResponse,
    ServiceApplicationStatusUpdate,
    ServiceApplicationDetailResponse

)
from app.services import service_service
from app.dependencies.auth import get_current_user


router = APIRouter(
    prefix="/services",
    tags=["Services"]
)


# Create a service
@router.post("/", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    service_data: ServiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.candidate:
        raise HTTPException(status_code=403, detail="Only candidates can post services")

    return service_service.create_service(db, service_data, current_user.id)


# View all active services
@router.get("/", response_model=list[ServiceResponse])
def get_services(db: Session = Depends(get_db)):
    return service_service.get_all_services(db)


# View one service
@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(service_id: int, db: Session = Depends(get_db)):
    service = service_service.get_service_by_id(db, service_id)

    if not service or service.status != "approved":
        raise HTTPException(status_code=404, detail="Service not found")

    return service


# Update your own service
@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    service_data: ServiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.candidate:
        raise HTTPException(status_code=403, detail="Only candidates can update services")

    service = service_service.get_service_by_id(db, service_id)

    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    if service.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You cannot update another user's service")

    return service_service.update_service(db, service, service_data)


# Delete your own service
@router.delete("/{service_id}")
def delete_service(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.candidate:
        raise HTTPException(status_code=403, detail="Only candidates can delete services")

    service = service_service.get_service_by_id(db, service_id)

    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    if service.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You cannot delete another user's service")

    service_service.delete_service(db, service)

    return {"message": "Service deleted successfully"}


# Apply for another candidate's service
@router.post("/{service_id}/apply", response_model=ServiceApplicationResponse, status_code=status.HTTP_201_CREATED)
def apply_for_service(
    service_id: int,
    application_data: ServiceApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.candidate:
        raise HTTPException(status_code=403, detail="Only candidates can apply")

    service = service_service.get_service_by_id(db, service_id)

    if not service or service.status != "approved":
        raise HTTPException(status_code=404, detail="Active service not found")

    if service.owner_id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot apply for your own service")

    existing = db.query(ServiceApplication).filter_by(
        service_id=service_id,
        candidate_id=current_user.id
    ).first()

    if existing:
        raise HTTPException(status_code=409, detail="You have already applied for this service")

    return service_service.apply_for_service(
        db,
        service_id,
        current_user.id,
        application_data.message
    )


# View detailed applications received for your own service
@router.get("/{service_id}/applications", response_model=list[ServiceApplicationDetailResponse])
def view_service_applications(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.candidate:
        raise HTTPException(
            status_code=403,
            detail="Only candidates can view service applications"
        )

    service = service_service.get_service_by_id(db, service_id)

    if not service:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    if service.owner_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot view these applications"
        )

    results = (
        db.query(ServiceApplication, User, CandidateProfile)
        .join(
            User,
            User.id == ServiceApplication.candidate_id
        )
        .outerjoin(
            CandidateProfile,
            CandidateProfile.user_id == User.id
        )
        .filter(ServiceApplication.service_id == service_id)
        .order_by(ServiceApplication.created_at.desc())
        .all()
    )

    applications = []

    for application, applicant, profile in results:
        applications.append({
            "id": application.id,
            "service_id": application.service_id,
            "candidate_id": application.candidate_id,
            "message": application.message,
            "status": application.status,
            "created_at": application.created_at,
            "applicant_name": applicant.name,
            "applicant_email": applicant.email,
            "applicant_profile": {
                "headline": profile.headline if profile else None,
                "years_experience": (
                    profile.years_experience if profile else 0
                ),
                "location": profile.location if profile else None,
                "cv_available": bool(
                    profile and profile.cv_path
                )
            }
        })

    return applications


# Accept or reject an application to your service
@router.patch("/applications/{application_id}/status", response_model=ServiceApplicationResponse)
def update_service_application_status(
    application_id: int,
    status_data: ServiceApplicationStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    application = service_service.get_service_application_by_id(db, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    service = service_service.get_service_by_id(db, application.service_id)

    if not service or service.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You cannot update this application")

    return service_service.update_service_application_status(
        db,
        application,
        status_data.status
    )
