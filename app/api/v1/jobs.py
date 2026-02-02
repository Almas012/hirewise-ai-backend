from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_db
from app.schemas.job import JobCreate, JobResponse, JobUpdate, JobFitAnalysisResponse
from app.models.job import Job
from app.models.user import User
from app.models.job_seeker_profile import JobSeekerProfile
from app.api.dependencies.roles import require_recruiter, require_job_seeker
from app.api.dependencies.auth import get_current_user
from typing import List
from fastapi import HTTPException
from app.services.ai_job_analyzer import analyze_job_fit

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_job(
    job_in: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    job = Job(
        title=job_in.title,
        description=job_in.description,
        skills_required=job_in.skills_required,
        location=job_in.location,
        job_type=job_in.job_type,
        recruiter_id=current_user.id,
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return job

@router.get(
    "",
    response_model=List[JobResponse],
    status_code=status.HTTP_200_OK,
)
def get_all_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    search: str | None = None,
    role: str | None = None,
    location: str | None = None,
):
    query = db.query(Job).options(joinedload(Job.recruiter))

    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            (Job.title.ilike(search_filter)) |
            (Job.description.ilike(search_filter)) |
            (Job.skills_required.ilike(search_filter))
        )

    if role:
        query = query.filter(Job.title.ilike(f"%{role}%"))

    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))

    return query.order_by(Job.created_at.desc()).all()

@router.get(
    "/my",
    response_model=List[JobResponse],
    status_code=status.HTTP_200_OK,
)
def get_my_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    jobs = (
        db.query(Job).options(joinedload(Job.recruiter))
        .filter(Job.recruiter_id == current_user.id)
        .order_by(Job.created_at.desc())
        .all()
    )

    return jobs
 
@router.get(
    "/{job_id}",
    response_model=JobResponse,
    status_code=status.HTTP_200_OK,
)
def get_job_by_id(
    job_id: int,
    db: Session = Depends(get_db),
):
    job = db.query(Job).options(joinedload(Job.recruiter)).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    return job

@router.put(
    "/{job_id}",
    response_model=JobResponse,
    status_code=status.HTTP_200_OK,
)
def update_job(
    job_id: int,
    job_in: JobUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    if job.recruiter_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to update this job",
        )

    for field, value in job_in.model_dump(exclude_unset=True).items():
        setattr(job, field, value)

    db.commit()
    db.refresh(job)

    return job

@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_recruiter),
):
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    if job.recruiter_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to delete this job",
        )

    db.delete(job)
    db.commit()

    return None


@router.post(
    "/{job_id}/analyze-fit",
    response_model=JobFitAnalysisResponse,
    status_code=status.HTTP_200_OK,
)
def analyze_job_seeker_fit(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_job_seeker),
):
    """
    Analyzes the current job seeker's profile against a specific job
    to provide a role fit score, ATS score, and detailed feedback.
    """
    # 1. Fetch the job
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    # 2. Fetch the job seeker's profile
    profile = (
        db.query(JobSeekerProfile)
        .filter(JobSeekerProfile.user_id == current_user.id)
        .first()
    )

    # A complete profile is required for a meaningful analysis
    if not profile or not profile.skills or not profile.experience:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A complete job seeker profile is required. Please upload and submit your resume first.",
        )

    # 3. Call the AI service and return the structured response
    return analyze_job_fit(profile=profile, job=job)
