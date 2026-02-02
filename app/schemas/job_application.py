from pydantic import BaseModel
from datetime import datetime

class ApplicantSchema(BaseModel):
    full_name: str
    email: str

    class Config:
        from_attributes = True

class ApplicationResponse(BaseModel):
    id: int
    user_id: int
    job_id: int
    applied_at: datetime
    user: ApplicantSchema

    class Config:
        from_attributes = True
