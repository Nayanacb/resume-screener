from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_admin_user
from app.api.routes.jobs import job_out
from app.database.session import get_db
from app.models import JobPosting, MatchResult, Resume, User
from app.schemas import JobDetailOut, JobIn, Message
from app.services.job_providers.base import PROVIDERS
from app.services.job_service import seed_jobs, upsert_job

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/stats")
def stats(_: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    return {"users": db.scalar(select(func.count(User.id))), "resumes": db.scalar(select(func.count(Resume.id))),
            "matches": db.scalar(select(func.count(MatchResult.id))),
            "jobs": db.scalar(select(func.count(JobPosting.id))),
            "active_jobs": db.scalar(select(func.count(JobPosting.id)).where(JobPosting.is_active.is_(True)))}


@router.get("/jobs", response_model=list[JobDetailOut])
def all_jobs(_: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(JobPosting).options(selectinload(JobPosting.skills)).order_by(JobPosting.id.desc())).all()
    return [job_out(j, set(), JobDetailOut) for j in rows]


@router.post("/jobs", response_model=JobDetailOut, status_code=201)
def create_job(body: JobIn, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    job = upsert_job(db, {**body.model_dump(), "source": "manual"}, created_by_id=admin.id)
    return job_out(job, set(), JobDetailOut)


@router.put("/jobs/{job_id}", response_model=JobDetailOut)
def update_job(job_id: int, body: JobIn, _: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    job = db.get(JobPosting, job_id)
    if not job:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job_out(upsert_job(db, body.model_dump(), job=job), set(), JobDetailOut)


@router.delete("/jobs/{job_id}", response_model=Message)
def delete_job(job_id: int, _: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    job = db.get(JobPosting, job_id)
    if not job:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    db.delete(job)
    db.commit()
    return Message(message="Job deleted.")


@router.post("/jobs/import/{provider}", response_model=Message)
def import_jobs(provider: str, _: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    if provider not in PROVIDERS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown provider. Available: {', '.join(PROVIDERS)}")
    n = seed_jobs(db, PROVIDERS[provider]().fetch())
    return Message(message=f"Imported {n} new job postings from '{provider}'.")
