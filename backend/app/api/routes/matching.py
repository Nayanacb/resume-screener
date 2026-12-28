import time

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import JobPosting, MatchResult, MatchSkillBreakdown, Resume, User
from app.schemas import AnalyzeIn, MatchDetailOut, MatchListOut, MatchSummaryOut, Message
from app.services.ml_engine import get_engine, job_profile, resume_profile
from app.services.resume_service import get_owned_resume

import app.ml  # noqa: F401
from ml.scoring.scorer import JobProfile

router = APIRouter(prefix="/api/matching", tags=["Matching"])


def to_summary(m: MatchResult) -> MatchSummaryOut:
    out = MatchSummaryOut.model_validate(m)
    if m.resume is not None:
        out.resume_title, out.resume_version = m.resume.title, m.resume.version
    return out


def to_detail(m: MatchResult) -> MatchDetailOut:
    a = m.analysis or {}
    base = to_summary(m).model_dump()
    return MatchDetailOut(
        **base, job_description=m.job_description, method=m.method, duration_ms=m.duration_ms,
        matched_skills=a.get("matched_skills", []), partial_skills=a.get("partial_skills", []),
        missing_skills=a.get("missing_skills", []), skill_breakdown=m.skill_breakdown,
        strengths=a.get("strengths", []), improvements=a.get("improvements", []), suggestions=a.get("suggestions", []),
        explanation=a.get("explanation", []), weights=a.get("weights", {}), effective_weights=a.get("effective_weights", {}),
        details=a.get("details", {}), embedding_similarity=a.get("embedding_similarity"),
        tfidf_similarity=a.get("tfidf_similarity"))


def _owned_match(db: Session, user: User, match_id: int) -> MatchResult:
    m = db.scalar(select(MatchResult).where(MatchResult.id == match_id, MatchResult.user_id == user.id)
                  .options(selectinload(MatchResult.skill_breakdown), selectinload(MatchResult.resume)))
    if not m:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Match result not found")
    return m


@router.post("/analyze", response_model=MatchDetailOut, status_code=201)
def analyze(body: AnalyzeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = get_owned_resume(db, user, body.resume_id)
    if not (resume.raw_text or "").strip():
        raise HTTPException(422, "This resume has no extracted text to analyse")
    job = None
    if body.job_id:
        job = db.scalar(select(JobPosting).where(JobPosting.id == body.job_id, JobPosting.is_active.is_(True))
                        .options(selectinload(JobPosting.skills)))
        if not job:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
        jp, jd, title, company = job_profile(job), job.description, job.title, job.company
    else:
        jd = body.job_description.strip()
        title, company = (body.job_title or "").strip() or None, (body.company or "").strip() or None
        jp = JobProfile(description=jd, title=title or "")
    t0 = time.perf_counter()
    try:
        out = get_engine().match(resume_profile(resume), jp)
    except ValueError as e:
        raise HTTPException(422, str(e))
    ms = int((time.perf_counter() - t0) * 1000)
    d = out.to_dict()
    analysis = {k: d[k] for k in ("matched_skills", "partial_skills", "missing_skills", "strengths", "improvements",
                                  "suggestions", "explanation", "weights", "effective_weights", "details",
                                  "embedding_similarity", "tfidf_similarity")}
    m = MatchResult(user_id=user.id, resume_id=resume.id, job_posting_id=job.id if job else None, job_title=title,
                    company=company, job_description=jd, overall_score=out.overall_score,
                    semantic_score=out.semantic_score, skill_score=out.skill_score,
                    experience_score=out.experience_score, education_score=out.education_score,
                    method=out.method, analysis=analysis, duration_ms=ms)
    m.skill_breakdown = [MatchSkillBreakdown(skill=i.skill, status=i.status, importance=i.importance,
                                             matched_with=i.matched_with) for i in out.skill_breakdown]
    db.add(m)
    db.commit()
    return to_detail(_owned_match(db, user, m.id))


@router.get("/history", response_model=MatchListOut)
def history(resume_id: int | None = None, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = select(MatchResult).where(MatchResult.user_id == user.id)
    if resume_id:
        q = q.where(MatchResult.resume_id == resume_id)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.scalars(q.options(selectinload(MatchResult.resume)).order_by(MatchResult.created_at.desc(), MatchResult.id.desc())
                      .limit(limit).offset(offset)).all()
    return MatchListOut(items=[to_summary(m) for m in rows], total=total)


@router.get("/{match_id}", response_model=MatchDetailOut)
def get_match(match_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return to_detail(_owned_match(db, user, match_id))


@router.delete("/{match_id}", response_model=Message)
def delete_match(match_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_owned_match(db, user, match_id))
    db.commit()
    return Message(message="Match deleted.")
