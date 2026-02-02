from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random

from app.schemas.auth import (
    SignUpRequest,
    SignInRequest,
    TokenResponse,
    VerifyOtpSchema,
)
from app.services.auth_service import register_user, authenticate_user
from app.core.security import create_access_token, create_refresh_token
from app.core.deps import get_db
from app.models.user import User
from app.core.email import send_otp_email


router = APIRouter()


# ===========================
# SIGNUP
# ===========================
@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(payload: SignUpRequest, db: Session = Depends(get_db)):
    otp = str(random.randint(100000, 999999))

    user = register_user(
        db=db,
        full_name=payload.full_name,
        email=payload.email,
        password=payload.password,
        role=payload.role,
        company_name=payload.companyName,
        company_size=payload.companySize,
    )

    # Email verification fields
    user.email_otp = otp
    user.otp_expires_at = datetime.utcnow() + timedelta(minutes=10)
    user.is_email_verified = False

    db.commit()
    db.refresh(user)

    # TEMP: replace with email sender later
    send_otp_email(user.email, otp)


    return {
        "message": "User registered successfully. Please verify your email.",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
            "is_email_verified": user.is_email_verified,
        },
    }


# ===========================
# VERIFY EMAIL OTP
# ===========================
@router.post("/verify-email")
def verify_email(data: VerifyOtpSchema, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_email_verified:
        return {"message": "Email already verified"}

    if user.email_otp != data.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    if datetime.utcnow() > user.otp_expires_at:
        raise HTTPException(status_code=400, detail="OTP expired")

    user.is_email_verified = True
    user.email_otp = None
    user.otp_expires_at = None

    db.commit()

    return {"message": "Email verified successfully"}


# ===========================
# SIGNIN
# ===========================
@router.post("/signin", response_model=TokenResponse)
def signin(payload: SignInRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.email, payload.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Please verify your email.",
        )

    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "role": user.role.value,
        }
    )

    refresh_token = create_refresh_token(
        {"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }
