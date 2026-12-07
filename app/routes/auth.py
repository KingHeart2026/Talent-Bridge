from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.user import UserRegister, UserResponse
from app.schemas.token import TokenResponse
from app.services.email_service import send_verification_email, send_password_reset_email
from app.config import settings
from app.models.user import User, UserRole
from app.services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
    create_email_verification_token,
    verify_email_verification_token,
    create_password_reset_token,
    verify_password_reset_token
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_data: UserRegister, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_data.email).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role=UserRole(user_data.role),
        is_email_verified=False
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except Exception:
        db.rollback()
        raise

    verification_token = create_email_verification_token(
        new_user.id
    )

    verification_url = (
        f"{settings.BACKEND_URL}/api/v1/auth/verify-email"
        f"?token={verification_token}"
    )

    try:
        send_verification_email(
            recipient_email=new_user.email,
            recipient_name=new_user.name,
            verification_url=verification_url
        )
    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Your account was created, but the verification "
                "email could not be sent. Please try again later."
            )
        )

    return new_user


@router.get("/verify-email")
def verify_email(token: str, db: Session = Depends(get_db)):
    user_id = verify_email_verification_token(token)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification link"
        )

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if user.is_email_verified:
        return {
            "message": "Email address is already verified"
        }

    user.is_email_verified = True
    db.commit()

    return {
        "message": "Email address verified successfully. You can now log in."
    }


@router.post("/resend-verification")
def resend_verification_email(email: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()

    
    success_message = {
        "message": "If the account exists and is not verified, a verification email will be sent."
    }

    if not user or user.is_email_verified:
        return success_message

    verification_token = create_email_verification_token(user.id)

    verification_url = (
        f"{settings.BACKEND_URL}/api/v1/auth/verify-email"
        f"?token={verification_token}"
    )

    try:
        send_verification_email(
            recipient_email=user.email,
            recipient_name=user.name,
            verification_url=verification_url
        )
    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send verification email. Please try again later."
        )

    return success_message


@router.post("/forgot-password")
def forgot_password(email: str = Body(..., embed=True), db: Session = Depends(get_db)):
    success_message = {
        "message": "If an account exists with this email, a password reset link will be sent."
    }

    user = db.query(User).filter(User.email == email).first()

    if not user:
        return success_message

    reset_token = create_password_reset_token(user.id)

    reset_url = (
        f"{settings.BACKEND_URL}/api/v1/auth/reset-password"
        f"?token={reset_token}"
    )

    try:
        send_password_reset_email(
            recipient_email=user.email,
            recipient_name=user.name,
            reset_url=reset_url
        )
    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send password reset email. Please try again later."
        )

    return success_message



@router.post("/reset-password")
def reset_password(
    token: str,
    new_password: str = Body(..., embed=True),
    db: Session = Depends(get_db)
):

    user_id = verify_password_reset_token(token)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset link."
        )

    
    if len(new_password) < 7 or len(new_password) > 128:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must be between 7 and 128 characters."
        )

    
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    user.hashed_password = hash_password(new_password)
    db.commit()

    return {
        "message": "Password reset successfully. You can now log in."
    }



@router.post("/login", response_model=TokenResponse)
def login_user(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()

    if not user or not verify_password(
        form_data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )

    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before logging in"
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer"
    }
