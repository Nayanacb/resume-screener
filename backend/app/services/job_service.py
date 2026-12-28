from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.ml  # noqa: F401
from ml.preprocessing.skills import extract_job_skills, normalize_skill_list

from app.models import JobPosting, JobSkill


def build_skills(description: str, required: list[str] | None, preferred: list[str] | None) -> list[JobSkill]:
    """Use explicitly supplied skill lists when given, otherwise extract them from the description."""
    if required is None and preferred is None:
        found = extract_job_skills(description)
        return [JobSkill(name=n, is_required=(lvl == "required")) for n, lvl in found.items()]
    req = normalize_skill_list(required or [])
    pref = [p for p in normalize_skill_list(preferred or []) if p.lower() not in {r.lower() for r in req}]
    return [JobSkill(name=n[:80], is_required=True) for n in req] + [JobSkill(name=n[:80], is_required=False) for n in pref]


def upsert_job(db: Session, data: dict, created_by_id: int | None = None, job: JobPosting | None = None) -> JobPosting:
    data = dict(data)
    req, pref = data.pop("required_skills", None), data.pop("preferred_skills", None)
    if data.get("apply_url") is not None:
        data["apply_url"] = str(data["apply_url"])
    if not data.get("summary"):
        first = next((ln.strip("- ").strip() for ln in data["description"].split("\n") if len(ln.split()) > 5), "")
        data["summary"] = first[:300]
    if job is None:
        job = JobPosting(created_by_id=created_by_id, **data)
        db.add(job)
    else:
        for k, v in data.items():
            setattr(job, k, v)
    job.skills = build_skills(job.description, req, pref)
    db.commit()
    db.refresh(job)
    return job


def seed_jobs(db: Session, jobs: list[dict]) -> int:
    """Insert jobs that don't already exist (matched by title+company+source). Returns number inserted."""
    added = 0
    for j in jobs:
        exists = db.scalar(select(JobPosting.id).where(JobPosting.title == j["title"], JobPosting.company == j["company"],
                                                       JobPosting.source == j.get("source", "manual")))
        if exists:
            continue
        upsert_job(db, j)
        added += 1
    return added
