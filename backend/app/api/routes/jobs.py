from __future__ import annotations

import threading
from collections import OrderedDict
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import Bookmark, JobPosting, JobSkill, MatchResult, Resume, User
from app.schemas import JobDetailOut, JobListOut, JobOut, Message, RecommendationsOut, RecommendedJobOut
from app.services.ml_engine import get_engine, job_profile, resume_profile
from app.services.resume_service import get_owned_resume

import app.ml  # noqa: F401
from ml.scoring.recommender import rank_jobs

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])

# Small LRU cache of recommendation scores: key = (resume id, resume updated_at, jobs signature)
_cache: OrderedDict = OrderedDict()
_cache_lock = threading.Lock()
_key_locks: dict = {}


def job_out(job: JobPosting, bookmarked: set[int], cls=JobOut, **extra):
    data = {c: getattr(job, c) for c in ("id", "title", "company", "location", "employment_type", "experience_min",
                                          "experience_max", "experience_level", "summary", "apply_url", "source",
                                          "is_sample", "created_at")}
    data["required_skills"] = [s.name for s in job.skills if s.is_required]
    data["preferred_skills"] = [s.name for s in job.skills if not s.is_required]
    data["is_bookmarked"] = job.id in bookmarked
    if cls is JobDetailOut:
        data["description"] = job.description
    data.update(extra)
    return cls(**data)


def bookmarked_ids(db: Session, user: User) -> set[int]:
    return set(db.scalars(select(Bookmark.job_id).where(Bookmark.user_id == user.id)).all())


def filtered_jobs(q: str | None, location: str | None, employment_type: str | None, experience_level: str | None,
                  skill: str | None, max_experience: float | None):
    stmt = select(JobPosting).where(JobPosting.is_active.is_(True))
    if q:
        like = f"%{q.strip()[:80]}%"
        stmt = stmt.where(or_(JobPosting.title.ilike(like), JobPosting.company.ilike(like)))
    if location:
        stmt = stmt.where(JobPosting.location.ilike(f"%{location.strip()[:80]}%"))
    if employment_type:
        stmt = stmt.where(JobPosting.employment_type == employment_type)
    if experience_level:
        stmt = stmt.where(JobPosting.experience_level == experience_level)
    if max_experience is not None:
        stmt = stmt.where(JobPosting.experience_min <= max_experience)
    if skill:
        stmt = stmt.where(JobPosting.id.in_(select(JobSkill.job_id).where(JobSkill.name.ilike(skill.strip()[:80]))))
    return stmt.options(selectinload(JobPosting.skills))


@router.get("", response_model=JobListOut)
def list_jobs(q: str | None = None, location: str | None = None, employment_type: str | None = None,
              experience_level: str | None = None, skill: str | None = None,
              max_experience: float | None = Query(None, ge=0, le=50),
              page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = filtered_jobs(q, location, employment_type, experience_level, skill, max_experience)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(JobPosting.created_at.desc(), JobPosting.id.desc())
                      .limit(page_size).offset((page - 1) * page_size)).all()
    bm = bookmarked_ids(db, user)
    return JobListOut(items=[job_out(j, bm) for j in rows], total=total, page=page, page_size=page_size)


@router.get("/filters")
def filter_options(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    active = JobPosting.is_active.is_(True)
    return {
        "locations": sorted(set(db.scalars(select(JobPosting.location).where(active)).all())),
        "employment_types": sorted(set(db.scalars(select(JobPosting.employment_type).where(active)).all())),
        "experience_levels": sorted(set(db.scalars(select(JobPosting.experience_level).where(active)).all())),
    }


@router.get("/recommended", response_model=RecommendationsOut)
def recommended(resume_id: int | None = None, q: str | None = None, location: str | None = None,
                employment_type: str | None = None, experience_level: str | None = None, skill: str | None = None,
                max_experience: float | None = Query(None, ge=0, le=50),
                min_score: float = Query(0, ge=0, le=100),
                sort: Literal["relevance", "match", "recent"] = "relevance",
                limit: int = Query(20, ge=1, le=100),
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if resume_id:
        resume = get_owned_resume(db, user, resume_id)
    else:
        resume = db.scalar(select(Resume).where(Resume.user_id == user.id, Resume.status == "parsed")
                           .options(selectinload(Resume.parsed), selectinload(Resume.skills))
                           .order_by(Resume.created_at.desc(), Resume.id.desc()).limit(1))
    if not resume:
        return RecommendationsOut(resume_id=None, resume_title=None, method=None, items=[], total=0)

    jobs = db.scalars(filtered_jobs(q, location, employment_type, experience_level, skill, max_experience)).all()
    if not jobs:
        return RecommendationsOut(resume_id=resume.id, resume_title=resume.title, method=None, items=[], total=0)

    key = (resume.id, resume.updated_at.isoformat(), tuple(sorted((j.id, j.updated_at.isoformat()) for j in jobs)))
    with _cache_lock:
        cached = _cache.get(key)
        key_lock = _key_locks.setdefault(key, threading.Lock())
    if cached is None:
        # Per-key lock: concurrent identical requests wait for one computation instead of all
        # recomputing the same ranking (cache stampede).
        with key_lock:
            with _cache_lock:
                cached = _cache.get(key)
            if cached is None:
                ranked = rank_jobs(get_engine(), resume_profile(resume), [(j.id, job_profile(j)) for j in jobs])
                cached = [(r.job_id, r.result.overall_score, r.result.skill_score, r.result.matched_skills,
                           r.result.missing_skills, r.result.method) for r in ranked]
                with _cache_lock:
                    _cache[key] = cached
                    while len(_cache) > 64:
                        old_key, _ = _cache.popitem(last=False)
                        _key_locks.pop(old_key, None)

    by_id = {j.id: j for j in jobs}
    rows = [c for c in cached if c[1] >= min_score]
    if sort == "match":  # pure overall-score order
        rows.sort(key=lambda c: c[1], reverse=True)
    elif sort == "recent":
        rows.sort(key=lambda c: by_id[c[0]].created_at, reverse=True)
    # "relevance" keeps the engine ranking (overall score, tie-broken by skill coverage)
    bm = bookmarked_ids(db, user)
    items = [job_out(by_id[jid], bm, RecommendedJobOut, match_score=score, skill_score=sk, matched_skills=ms,
                     missing_skills=miss) for jid, score, sk, ms, miss, _ in rows[:limit]]
    return RecommendationsOut(resume_id=resume.id, resume_title=resume.title,
                              method=cached[0][5] if cached else None, items=items, total=len(rows))


@router.get("/bookmarks", response_model=list[JobOut])
def list_bookmarks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Bookmark).where(Bookmark.user_id == user.id)
                      .options(selectinload(Bookmark.job).selectinload(JobPosting.skills))
                      .order_by(Bookmark.created_at.desc())).all()
    ids = {b.job_id for b in rows}
    return [job_out(b.job, ids) for b in rows]


@router.get("/{job_id}", response_model=JobDetailOut)
def get_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.scalar(select(JobPosting).where(JobPosting.id == job_id, JobPosting.is_active.is_(True))
                    .options(selectinload(JobPosting.skills)))
    if not job:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    last = db.scalar(select(MatchResult.overall_score).where(MatchResult.user_id == user.id, MatchResult.job_posting_id == job.id)
                     .order_by(MatchResult.created_at.desc()).limit(1))
    return job_out(job, bookmarked_ids(db, user), JobDetailOut, match_score=last)


@router.post("/{job_id}/bookmark", response_model=Message, status_code=201)
def add_bookmark(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.scalar(select(JobPosting.id).where(JobPosting.id == job_id, JobPosting.is_active.is_(True))):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    if db.scalar(select(Bookmark.id).where(Bookmark.user_id == user.id, Bookmark.job_id == job_id)):
        return Message(message="Already bookmarked.")
    db.add(Bookmark(user_id=user.id, job_id=job_id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
    return Message(message="Job bookmarked.")


@router.delete("/{job_id}/bookmark", response_model=Message)
def remove_bookmark(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = db.scalar(select(Bookmark).where(Bookmark.user_id == user.id, Bookmark.job_id == job_id))
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bookmark not found")
    db.delete(b)
    db.commit()
    return Message(message="Bookmark removed.")
