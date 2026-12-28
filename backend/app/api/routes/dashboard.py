from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import Bookmark, MatchResult, Resume, User

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
def summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    total_resumes = db.scalar(select(func.count(Resume.id)).where(Resume.user_id == user.id))
    agg = db.execute(select(func.count(MatchResult.id), func.avg(MatchResult.overall_score), func.max(MatchResult.overall_score))
                     .where(MatchResult.user_id == user.id)).one()
    saved = db.scalar(select(func.count(Bookmark.id)).where(Bookmark.user_id == user.id))
    latest = db.scalar(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc(), Resume.id.desc()).limit(1))
    return {
        "full_name": user.full_name,
        "total_resumes": total_resumes,
        "total_matches": agg[0],
        "average_score": round(float(agg[1]), 1) if agg[1] is not None else None,
        "best_score": round(float(agg[2]), 1) if agg[2] is not None else None,
        "saved_jobs": saved,
        "latest_resume": {"id": latest.id, "title": latest.title, "version": latest.version,
                          "created_at": latest.created_at} if latest else None,
    }


@router.get("/activity")
def activity(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resumes = db.scalars(select(Resume).where(Resume.user_id == user.id).options(selectinload(Resume.skills))
                         .order_by(Resume.created_at.asc(), Resume.id.asc())).all()
    stats = {rid: (cnt, avg, best) for rid, cnt, avg, best in db.execute(
        select(MatchResult.resume_id, func.count(MatchResult.id), func.avg(MatchResult.overall_score),
               func.max(MatchResult.overall_score)).where(MatchResult.user_id == user.id)
        .group_by(MatchResult.resume_id)).all()}
    # Score trend across resume versions (chronological): average & best score per resume version
    trend = [{"resume_id": r.id, "label": f"{r.title[:18]} v{r.version}", "created_at": r.created_at,
              "average_score": round(float(stats[r.id][1]), 1), "best_score": round(float(stats[r.id][2]), 1),
              "matches": stats[r.id][0]} for r in resumes if r.id in stats]
    recent_matches = db.scalars(select(MatchResult).where(MatchResult.user_id == user.id)
                                .options(selectinload(MatchResult.resume))
                                .order_by(MatchResult.created_at.desc(), MatchResult.id.desc()).limit(6)).all()
    return {
        "recent_resumes": [{"id": r.id, "title": r.title, "version": r.version, "file_type": r.file_type,
                            "status": r.status, "skill_count": len(r.skills), "created_at": r.created_at}
                           for r in reversed(resumes[-5:])],
        "recent_matches": [{"id": m.id, "job_title": m.job_title, "company": m.company,
                            "overall_score": m.overall_score, "resume_title": m.resume.title if m.resume else None,
                            "resume_version": m.resume.version if m.resume else None,
                            "created_at": m.created_at} for m in recent_matches],
        "score_trend": trend,
    }
