from fastapi import Depends, HTTPException, status
from app.api.dependencies.auth import get_current_user
from app.models.user import UserRole


def require_recruiter(user=Depends(get_current_user)):
    if user.role != UserRole.recruiter:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Recruiter access required",
        )
    return user


def require_job_seeker(user=Depends(get_current_user)):
    if user.role != UserRole.job_seeker:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Job seeker access required",
        )
    return user
