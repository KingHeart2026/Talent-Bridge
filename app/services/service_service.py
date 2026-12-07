from sqlalchemy.orm import Session
from app.models.service import Service, ServiceApplication
from app.schemas.service import ServiceCreate, ServiceUpdate


def create_service(db: Session, service_data: ServiceCreate, user_id: int):
    new_service = Service(
        **service_data.model_dump(),
        owner_id=user_id,
        status="pending"
    )

    try:
        db.add(new_service)
        db.commit()
        db.refresh(new_service)
        return new_service
    except Exception:
        db.rollback()
        raise


def get_all_services(db: Session):
    return (
        db.query(Service)
        .filter(Service.status == "approved")
        .order_by(Service.created_at.desc())
        .all()
    )


def get_service_by_id(db: Session, service_id: int):
    return db.query(Service).filter(Service.id == service_id).first()


def update_service(db: Session, service: Service, service_data: ServiceUpdate):
    update_data = service_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(service, key, value)

    # Any edited service must be reviewed again.
    service.status = "pending"
    service.rejection_reason = None
    service.reviewed_by = None
    service.reviewed_at = None

    try:
        db.commit()
        db.refresh(service)
        return service
    except Exception:
        db.rollback()
        raise


def delete_service(db: Session, service: Service):
    try:
        db.query(ServiceApplication).filter(
            ServiceApplication.service_id == service.id
        ).delete(synchronize_session=False)

        db.delete(service)
        db.commit()
    except Exception:
        db.rollback()
        raise


def apply_for_service(
    db: Session,
    service_id: int,
    candidate_id: int,
    message: str | None = None
):
    application = ServiceApplication(
        service_id=service_id,
        candidate_id=candidate_id,
        message=message
    )

    try:
        db.add(application)
        db.commit()
        db.refresh(application)
        return application
    except Exception:
        db.rollback()
        raise


def get_service_applications(db: Session, service_id: int):
    return db.query(ServiceApplication).filter(
        ServiceApplication.service_id == service_id
    ).all()


def get_service_application_by_id(db: Session, application_id: int):
    return db.query(ServiceApplication).filter(
        ServiceApplication.id == application_id
    ).first()


def update_service_application_status(
    db: Session,
    application: ServiceApplication,
    new_status: str
):
    application.status = new_status

    try:
        db.commit()
        db.refresh(application)
        return application
    except Exception:
        db.rollback()
        raise
