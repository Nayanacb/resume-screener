from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import MatchResult, Resume, User
from app.services.resume_service import get_owned_resume, resume_stats

router = APIRouter(prefix="/api/history", tags=["History"])


@router.get("/resumes")
def resume_lineages(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Resumes grouped by lineage (all uploaded versions of the same resume)."""
    rows = db.scalars(select(Resume).where(Resume.user_id == user.id).options(selectinload(Resume.skills))
                      .order_by(Resume.lineage_id, Resume.version)).all()
    stats = resume_stats(db, [r.id for r in rows])
    groups: dict[str, dict] = {}
    for r in rows:
        g = groups.setdefault(r.lineage_id, {"lineage_id": r.lineage_id, "title": r.title, "versions": []})
        cnt, best = stats.get(r.id, (0, None))
        g["title"] = r.title
        g["versions"].append({"id": r.id, "version": r.version, "title": r.title, "original_filename": r.original_filename,
                              "created_at": r.created_at, "skill_count": len(r.skills), "match_count": cnt,
                              "best_score": best, "status": r.status})
    return sorted(groups.values(), key=lambda g: g["versions"][-1]["created_at"], reverse=True)


@router.get("/compare")
def compare(a: int, b: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Compare two of the user's resumes: skill changes and scores on job descriptions both were matched against."""
    ra, rb = get_owned_resume(db, user, a), get_owned_resume(db, user, b)
    sa, sb = {s.name for s in ra.skills}, {s.name for s in rb.skills}

    def matches(r):
        ms = db.scalars(select(MatchResult).where(MatchResult.resume_id == r.id).order_by(MatchResult.created_at)).all()
        return {(m.job_posting_id or m.job_description.strip()[:500]): m for m in ms}, ms

    ma, all_a = matches(ra)
    mb, all_b = matches(rb)
    common = []
    for key in ma.keys() & mb.keys():
        x, y = ma[key], mb[key]
        common.append({"job_title": x.job_title or y.job_title or "Untitled job", "company": x.company or y.company,
                       "score_a": x.overall_score, "score_b": y.overall_score,
                       "delta": round(y.overall_score - x.overall_score, 1)})

    def avg(ms):
        return round(sum(m.overall_score for m in ms) / len(ms), 1) if ms else None

    def info(r, ms):
        p = r.parsed
        return {"id": r.id, "title": r.title, "version": r.version, "created_at": r.created_at,
                "skill_count": len(r.skills), "average_score": avg(ms), "match_count": len(ms),
                "experience_months": p.total_experience_months if p else 0,
                "projects": len(p.projects) if p else 0, "certifications": len(p.certifications) if p else 0}

    return {"a": info(ra, all_a), "b": info(rb, all_b),
            "skills_added": sorted(sb - sa), "skills_removed": sorted(sa - sb), "skills_common": sorted(sa & sb),
            "common_jobs": sorted(common, key=lambda c: -abs(c["delta"]))}
