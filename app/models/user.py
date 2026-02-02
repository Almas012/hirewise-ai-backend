from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from app.db.session import Base
from datetime import datetime
import enum
from sqlalchemy.orm import relationship

class UserRole(enum.Enum):
    recruiter = "recruiter"
    job_seeker = "job_seeker"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False)

    company_name = Column(String, nullable=True)
    company_size = Column(Integer, nullable=True)
    is_email_verified = Column(Boolean, default=False)

    email_otp = Column(String, nullable=True)
    otp_expires_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    applications = relationship(
    "JobApplication",
    back_populates="user",
    cascade="all, delete",
)
    jobs = relationship(
        "Job",
        back_populates="recruiter",
        cascade="all, delete",
    )

    job_seeker_profile = relationship(
        "JobSeekerProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete",
    )
