"""Backend-side glue between DB records and the standalone ML engine."""
from __future__ import annotations

import app.ml  # noqa: F401
from ml.embeddings.encoder import encoder_status, get_encoder
from ml.scoring.scorer import JobProfile, MatchEngine, ResumeProfile

from app.models import JobPosting, Resume

_engine: MatchEngine | None = None


def get_engine() -> MatchEngine:
    global _engine
    if _engine is None:
        _engine = MatchEngine()
    return _engine


def warmup() -> dict:
    get_encoder()
    return encoder_status()


def resume_profile(resume: Resume) -> ResumeProfile:
    p = resume.parsed
    edu_text = ""
    parts = [resume.raw_text or ""]
    if p:
        edu_text = "\n".join(" ".join(str(v) for v in (e.get("degree"), e.get("field"), e.get("institution")) if v)
                             for e in (p.education or []))
        # Include manually edited structured data so user corrections influence matching.
        if p.is_edited:
            parts.append(p.summary or "")
            parts += [f"{e.get('title') or ''} {e.get('company') or ''} {e.get('description') or ''}"
                      for e in (p.experience or []) + (p.internships or [])]
            parts += [f"{pr.get('name', '')} {pr.get('description') or ''}" for pr in (p.projects or [])]
            parts += list(p.certifications or [])
    return ResumeProfile(
        text="\n".join(x for x in parts if x),
        skills=[s.name for s in resume.skills],
        experience_months=p.total_experience_months if p else None,
        internship_months=p.internship_months if p else 0,
        degree_text=edu_text,
    )


def job_profile(job: JobPosting) -> JobProfile:
    skills = {s.name: ("required" if s.is_required else "preferred") for s in job.skills}
    return JobProfile(description=job.description, title=job.title, skills=skills or None,
                      min_years=job.experience_min, max_years=job.experience_max)
