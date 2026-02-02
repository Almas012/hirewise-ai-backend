from pydantic import BaseModel, EmailStr
from enum import Enum
from typing import Optional


class UserRole(str, Enum):
    recruiter = "recruiter"
    job_seeker = "job_seeker"


   
   

class SignUpRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: UserRole

    companyName: Optional[str] = None
    companySize: Optional[int] = None




class SignInRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class SignupSchema(BaseModel):
    email: EmailStr
    password: str
    role: str


class LoginSchema(BaseModel):
    email: EmailStr
    password: str


class VerifyOtpSchema(BaseModel):
    email: EmailStr
    otp: str