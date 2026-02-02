from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User, UserRole
from app.core.security import hash_password, verify_password


def register_user(
    db: Session,
    full_name: str,
    email: str,
    password: str,
    role: UserRole,
    company_name: str | None = None,
    company_size: int | None = None,
):
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Role-based validation
    if role == UserRole.recruiter:
        if not company_name or not company_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Recruiters must provide company name and size",
            )

    # Create user
    user = User(
        full_name=full_name,
        email=email,
        password=hash_password(password),
        role=role,
        company_name=company_name,
        company_size=company_size,
    )

    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str):
    user = db.query(User).filter(User.email == email).first()

    if not user:
        return None

    if not verify_password(password, user.password):
        return None

    return user
