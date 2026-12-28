from __future__ import annotations

import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.models import MatchResult, ParsedResumeData, Resume, ResumeSkill, User
from app.services.parsing.extractor import ResumeParseError, extract_text
from app.services.parsing.parser import parse_resume_text

import app.ml  # noqa: F401
from ml.preprocessing.skills import normalize_skill_list, skill_category


def upload_dir() -> Path:
    d = Path(get_settings().UPLOAD_DIR)
    d.mkdir(parents=True, exist_ok=True)
    return d


def file_path(resume: Resume) -> Path:
    # stored_filename is a server-generated UUID; never derived from user input.
    return upload_dir() / resume.stored_filename


def get_owned_resume(db: Session, user: User, resume_id: int) -> Resume:
    """Ownership check: a user can only ever load their own resumes (404 otherwise, to avoid leaking ids)."""
    r = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id)
                  .options(selectinload(Resume.parsed), selectinload(Resume.skills)))
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found")
    return r


def create_resume(db: Session, user: User, filename: str, content: bytes, title: str | None,
                  replaces_id: int | None) -> tuple[Resume, list[str]]:
    s = get_settings()
    if len(content) > s.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File exceeds the {s.MAX_UPLOAD_MB} MB limit")
    safe_name = os.path.basename(filename or "resume")[:200]
    t0 = time.perf_counter()
    try:
        extracted = extract_text(content, safe_name)
    except ResumeParseError as e:
        raise HTTPException(422, str(e))
    parsed = parse_resume_text(extracted.text)
    elapsed = int((time.perf_counter() - t0) * 1000)

    if replaces_id:
        prev = get_owned_resume(db, user, replaces_id)
        lineage = prev.lineage_id
        version = (db.scalar(select(func.max(Resume.version)).where(Resume.user_id == user.id, Resume.lineage_id == lineage)) or 0) + 1
        default_title = prev.title
    else:
        lineage, version = str(uuid.uuid4()), 1
        default_title = os.path.splitext(safe_name)[0][:160] or "My resume"

    stored = f"{uuid.uuid4().hex}.{extracted.file_type}"
    (upload_dir() / stored).write_bytes(content)
    try:
        resume = Resume(user_id=user.id, lineage_id=lineage, version=version, title=(title or default_title).strip()[:160],
                        original_filename=safe_name, stored_filename=stored, file_type=extracted.file_type,
                        file_size=len(content), status="parsed", raw_text=extracted.text[:200_000],
                        page_count=extracted.page_count, parse_ms=elapsed)
        snapshot = parsed.to_dict()
        resume.parsed = ParsedResumeData(
            full_name=parsed.full_name, email=parsed.email, phone=parsed.phone, summary=parsed.summary,
            education=parsed.education, experience=parsed.experience, internships=parsed.internships,
            projects=parsed.projects, certifications=parsed.certifications, achievements=parsed.achievements,
            links=parsed.links, total_experience_months=parsed.total_experience_months,
            internship_months=parsed.internship_months, highest_degree=parsed.highest_degree,
            original_extraction=snapshot)
        resume.skills = [ResumeSkill(name=sk["name"][:80], category=sk["category"], source="parsed") for sk in parsed.skills]
        db.add(resume)
        db.commit()
    except Exception:
        db.rollback()
        (upload_dir() / stored).unlink(missing_ok=True)
        raise
    db.refresh(resume)
    return resume, parsed.warnings


def update_resume(db: Session, resume: Resume, data: dict) -> Resume:
    p = resume.parsed
    if "title" in data and data["title"]:
        resume.title = data.pop("title").strip()
    else:
        data.pop("title", None)
    skills = data.pop("skills", None)
    changed = False
    for key, val in data.items():
        if val is None:
            continue
        setattr(p, key, val)
        changed = True
    if "experience" in data and data["experience"] is not None:
        p.total_experience_months = sum(int(e.get("duration_months") or 0) for e in data["experience"])
    if "internships" in data and data["internships"] is not None:
        p.internship_months = sum(int(e.get("duration_months") or 0) for e in data["internships"])
    if "education" in data and data["education"] is not None:
        top = max(data["education"], key=lambda e: e.get("level", 0), default=None)
        p.highest_degree = top.get("degree") if top else None
    if skills is not None:
        names = normalize_skill_list(skills)
        source = {s.name.lower(): s.source for s in resume.skills}
        resume.skills.clear()
        db.flush()  # delete old rows first so the (resume_id, name) unique constraint is respected
        resume.skills.extend(ResumeSkill(name=n[:80], category=skill_category(n), source=source.get(n.lower(), "manual"))
                             for n in names)
        changed = True
    if changed:
        p.is_edited = True
        p.edited_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(resume)
    return resume


def delete_resume(db: Session, resume: Resume) -> None:
    path = file_path(resume)
    db.delete(resume)
    db.commit()
    path.unlink(missing_ok=True)


def resume_stats(db: Session, resume_ids: list[int]) -> dict[int, tuple[int, float | None]]:
    if not resume_ids:
        return {}
    rows = db.execute(select(MatchResult.resume_id, func.count(MatchResult.id), func.max(MatchResult.overall_score))
                      .where(MatchResult.resume_id.in_(resume_ids)).group_by(MatchResult.resume_id)).all()
    return {rid: (cnt, best) for rid, cnt, best in rows}
