from fastapi import APIRouter
from app.api.v1 import auth, users, jobs, application, job_seeker



api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"]) 
api_router.include_router(users.router)
api_router.include_router(jobs.router)
api_router.include_router(application.router)
api_router.include_router(job_seeker.router)
