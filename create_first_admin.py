import getpass
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.user import User, UserRole
from app.services.auth_service import hash_password


def create_first_admin():
    db: Session = SessionLocal()

    try:
        # Check whether an administrator already exists
        existing_admin = db.query(User).filter(User.role == UserRole.admin).first()

        if existing_admin:
            print("An administrator already exists.")
            return

        print("\n=== TalentBridge First Admin Setup ===")

        name = input("Enter administrator name: ").strip()
        email = input("Enter administrator email: ").strip().lower()

        password = getpass.getpass("Enter administrator password: ")
        confirm_password = getpass.getpass("Confirm password: ")

        if not name or not email:
            print("Name and email are required.")
            return

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        # Check whether the email is already registered
        existing_user = db.query(User).filter(User.email == email).first()

        if existing_user:
            print("This email already belongs to an account.")
            print("Choose another email.")
            return

        admin = User(
            name=name,
            email=email,
            hashed_password=hash_password(password),
            role=UserRole.admin,
            is_active=True
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nFirst administrator created successfully!")
        print(f"Admin ID: {admin.id}")
        print(f"Admin email: {admin.email}")

    except Exception as error:
        db.rollback()
        print(f"Admin creation failed: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    create_first_admin()
