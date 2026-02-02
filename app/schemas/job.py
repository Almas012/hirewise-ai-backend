from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

class JobRecruiterInfo(BaseModel):
    company_name: Optional[str] = None
    class Config:
        from_attributes = True


class JobCreate(BaseModel):
    title: str
    description: str
    skills_required: str
    location: str | None = None
    job_type: str


class JobResponse(BaseModel):
    id: int
    title: str
    description: str
    skills_required: str
    location: str | None
    job_type: str
    created_at: datetime
    recruiter: JobRecruiterInfo
    class Config:
        from_attributes = True

class JobUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    skills_required: Optional[str] = None
    location: Optional[str] = None
    job_type: Optional[str] = None


class KeywordAnalysis(BaseModel):
    keyword: str
    found: bool


class JobFitAnalysisResponse(BaseModel):
    role_fit_score: int = Field(..., ge=0, le=100)
    ats_score: int = Field(..., ge=0, le=100)
    summary: str
    strengths: List[str]
    areas_for_improvement: List[str]
    keyword_analysis: List[KeywordAnalysis]
