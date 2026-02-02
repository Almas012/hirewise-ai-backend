from pydantic import BaseModel, EmailStr
from typing import List, Literal,Optional
from datetime import datetime

class ResumeUploadResponse(BaseModel):
    resume_path: str
    message: str



# schemas/job_seeker.py




class ExperienceItem(BaseModel):
    company: Optional[str] = None
    jobTitle: Optional[str] = None
    dates: Optional[List[str]] = []
    description: Optional[str] = None


class EducationItem(BaseModel):
    university: Optional[str] = None
    degree: Optional[str] = None
    gpa: Optional[str | float | int]


class JobSeekerProfileResponse(BaseModel):
    id: int
    user_id: int

    full_name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    resume_path: Optional[str] = None

    skills: Optional[list[str]]
    experience: Optional[list[ExperienceItem]]
    education: Optional[list[EducationItem]]

    is_ai_generated: bool
    source: Optional[str]

    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class JobSeekerProfileCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str]
    skills: list[str]
    experience: list[ExperienceItem]
    education: list[EducationItem]

class ParseAIResponse(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    skills: List[str] = []
    experience: List[ExperienceItem] = []
    education: List[EducationItem] = []
