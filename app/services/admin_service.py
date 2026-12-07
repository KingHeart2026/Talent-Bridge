from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User, UserRole
from app.services.auth_service import hash_password


def create_admin(db: Session, admin_data):
    existing_admin = db.query(User).filter(User.email == admin_data.email).first()

    if existing_admin:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists"
        )

    new_admin = User(
        name=admin_data.name,
        email=admin_data.email,
        hashed_password=hash_password(admin_data.password),
        role=UserRole.admin,
        is_active=True
    )

    try:
        db.add(new_admin)
        db.commit()
        db.refresh(new_admin)
        return new_admin

    except Exception:
        db.rollback()
        raise


def get_all_admins(db: Session):
    return (
        db.query(User)
        .filter(User.role == UserRole.admin)
        .order_by(User.id.desc())
        .all()
    )


def update_admin_status(db: Session, admin_id: int, is_active: bool, current_admin: User):
    target_admin = db.query(User).filter(User.id == admin_id, User.role == UserRole.admin).first()

    if not target_admin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Administrator not found"
        )

    if target_admin.id == current_admin.id and not is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own administrator account"
        )

    if not is_active and target_admin.is_active:
        active_admin_count = db.query(User).filter(
            User.role == UserRole.admin,
            User.is_active.is_(True)
        ).count()

        if active_admin_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The last active administrator cannot be deactivated"
            )

    target_admin.is_active = is_active

    try:
        db.commit()
        db.refresh(target_admin)
        return target_admin

    except Exception:
        db.rollback()
        raise
