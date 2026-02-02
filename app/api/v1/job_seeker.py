import os
import shutil
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_db
from app.models.job_seeker_profile import JobSeekerProfile
from app.models.user import User
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_job_seeker
from app.schemas.job_seeker import JobSeekerProfileCreate, JobSeekerProfileResponse, ParseAIResponse
from app.services.ai_resume_parser import parse_resume_with_ai
from app.services.resume_indexer import index_resume
from app.services.pdf_extractor import extract_text_from_pdf

router = APIRouter(prefix="/jobseeker", tags=["Job Seeker"])

UPLOAD_DIR = "uploads/resumes"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post(
    "/resume",
    status_code=status.HTTP_201_CREATED,
)
def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_job_seeker),
):
    # ✅ Validate file type
    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF resumes are allowed",
        )

    filename = f"user_{current_user.id}_resume.pdf"
    file_path = os.path.join(UPLOAD_DIR, filename)

    # ✅ Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # ✅ Extract text from PDF
    resume_text = extract_text_from_pdf(file_path)

    if not resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="Unable to extract text from resume",
        )

    # ✅ INDEX resume into Qdrant (THIS FIXES YOUR ERROR)
    index_resume(current_user.id, resume_text)

    # ✅ Check if profile already exists
    profile = (
        db.query(JobSeekerProfile)
        .filter(JobSeekerProfile.user_id == current_user.id)
        .first()
    )

    if profile:
        profile.resume_path = file_path
    else:
        profile = JobSeekerProfile(
            user_id=current_user.id,
            resume_path=file_path,
        )
        db.add(profile)

    db.commit()

    return {
        "message": "Resume uploaded and indexed successfully",
        "resume_path": file_path,
    }
 
@router.post(
    "/resume/parse-ai",
    response_model=ParseAIResponse
)
def parse_resume_ai(
    db: Session = Depends(get_db),
    current_user=Depends(require_job_seeker)
):
    # Service returns a dict, no need to parse JSON here
    ai_output = parse_resume_with_ai(current_user.id)

    profile = (
        db.query(JobSeekerProfile)
        .filter(JobSeekerProfile.user_id == current_user.id)
        .first()
    )

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Profile not found. Upload resume first."
        )

    profile.ai_data = ai_output
    profile.is_ai_generated = True
    db.commit()

    return ai_output

@router.post("/resume/submit", response_model=JobSeekerProfileResponse)
def submit_resume(
    payload: JobSeekerProfileCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_job_seeker),
):
    profile = db.query(JobSeekerProfile).filter(
        JobSeekerProfile.user_id == current_user.id
    ).first()

    data = payload.model_dump()

    if profile:
        # ✅ Explicit mapping (IMPORTANT)
        profile.full_name = data.get("full_name")
        profile.email = data.get("email")
        profile.phone = data.get("phone")

        profile.skills = data.get("skills")
        profile.experience = data.get("experience")
        profile.education = data.get("education")

        profile.source = "manual"
        profile.is_ai_generated = False
        profile.ai_data = data

    else:
        profile = JobSeekerProfile(
            user_id=current_user.id,
            resume_path="uploads/resumes/user_%s_resume.pdf" % current_user.id,  # REQUIRED
            full_name=data.get("full_name"),
            email=data.get("email"),
            phone=data.get("phone"),
            skills=data.get("skills"),
            experience=data.get("experience"),
            education=data.get("education"),
            source="manual",
            is_ai_generated=False,
            ai_data=data,
        )
        db.add(profile)

    db.commit()
    db.refresh(profile)
    return profile



@router.get("/resume/sub", response_model=JobSeekerProfileResponse)
def get_resume(
    db: Session = Depends(get_db),
    current_user=Depends(require_job_seeker),
):
    profile = db.query(JobSeekerProfile).filter(
        JobSeekerProfile.user_id == current_user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Resume not found"
        )

    return profile

@router.put("/profile", response_model=JobSeekerProfileResponse)
def update_profile(
    payload: JobSeekerProfileCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_job_seeker),
):
    profile = db.query(JobSeekerProfile).filter(
        JobSeekerProfile.user_id == current_user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    data = payload.model_dump()

    # Update fields
    profile.full_name = data.get("full_name")
    profile.email = data.get("email")
    profile.phone = data.get("phone")
    profile.skills = data.get("skills")
    profile.experience = data.get("experience")
    profile.education = data.get("education")
    
    profile.is_ai_generated = False
    profile.source = "manual"
    profile.ai_data = data

    db.commit()
    db.refresh(profile)
    return profile

@router.delete("/profile", status_code=status.HTTP_204_NO_CONTENT)
def delete_profile(
    db: Session = Depends(get_db),
    current_user=Depends(require_job_seeker),
):
    profile = db.query(JobSeekerProfile).filter(
        JobSeekerProfile.user_id == current_user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    # Optional: Delete the resume file from storage if it exists
    if profile.resume_path and os.path.exists(profile.resume_path):
        try:
            os.remove(profile.resume_path)
        except Exception:
            pass # Log error in production if needed

    db.delete(profile)
    db.commit()
    return None
