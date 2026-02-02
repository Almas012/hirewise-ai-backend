from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_db
from app.models.job import Job
from app.models.application import JobApplication
from app.models.user import User
from app.api.dependencies.roles import require_job_seeker
from app.api.dependencies.roles import require_recruiter
from app.schemas.job_application import ApplicationResponse

router = APIRouter(prefix="/jobs", tags=["Applications"])

@router.post(
    "/{job_id}/apply",
    status_code=status.HTTP_201_CREATED,
)
def apply_to_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_job_seeker),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    existing_application = (
        db.query(JobApplication)
        .filter(
            JobApplication.job_id == job_id,
            JobApplication.user_id == current_user.id,
        )
        .first()
    )

    if existing_application:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already applied to this job",
        )

    application = JobApplication(
        job_id=job_id,
        user_id=current_user.id,
    )

    db.add(application)
    db.commit()
    db.refresh(application)

    return {
        "message": "Application submitted successfully",
        "application_id": application.id,
    }

@router.get(
        "/{job_id}/applications",
    response_model=list[ApplicationResponse]
)
def get_applications_for_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    # 1️⃣ Check job exists & belongs to recruiter
    job = (
        db.query(Job)
        .filter(Job.id == job_id, Job.recruiter_id == current_user.id)
        .first()
    )

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found or not authorized"
        )

    # 2️⃣ Fetch applications
    applications = (
        db.query(JobApplication)
        .filter(JobApplication.job_id == job_id)
        .all()
    )

    return applications
