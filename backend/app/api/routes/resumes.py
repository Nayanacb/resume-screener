from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models import Resume, User
from app.schemas import Message, ResumeDetailOut, ResumeSummaryOut, ResumeUpdate
from app.services import resume_service as svc

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


def _summary(r: Resume, stats: dict) -> ResumeSummaryOut:
    cnt, best = stats.get(r.id, (0, None))
    out = ResumeSummaryOut.model_validate(r)
    out.skill_count, out.match_count, out.best_score = len(r.skills), cnt, best
    return out


def _detail(db: Session, r: Resume, warnings: list[str] | None = None) -> ResumeDetailOut:
    cnt, best = svc.resume_stats(db, [r.id]).get(r.id, (0, None))
    base = ResumeSummaryOut.model_validate(r).model_dump()
    base.update(skill_count=len(r.skills), match_count=cnt, best_score=best)
    if warnings is None:
        warnings = (r.parsed.original_extraction or {}).get("warnings", []) if r.parsed else []
    return ResumeDetailOut(**base, parsed=r.parsed, skills=r.skills, warnings=warnings,
                           text_preview=(r.raw_text or "")[:6000])


@router.post("/upload", response_model=ResumeDetailOut, status_code=201)
async def upload_resume(file: UploadFile = File(...), title: str | None = Form(default=None, max_length=160),
                        replaces_id: int | None = Form(default=None),
                        user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    limit = get_settings().MAX_UPLOAD_MB * 1024 * 1024
    content = await file.read(limit + 1)  # never read more than the limit into memory
    if len(content) > limit:
        raise HTTPException(413, f"File exceeds the {get_settings().MAX_UPLOAD_MB} MB limit")
    resume, warnings = svc.create_resume(db, user, file.filename or "resume", content, title, replaces_id)
    return _detail(db, resume, warnings)


@router.get("", response_model=list[ResumeSummaryOut])
def list_resumes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Resume).where(Resume.user_id == user.id).options(selectinload(Resume.skills))
                      .order_by(Resume.created_at.desc(), Resume.id.desc())).all()
    stats = svc.resume_stats(db, [r.id for r in rows])
    return [_summary(r, stats) for r in rows]


@router.get("/{resume_id}", response_model=ResumeDetailOut)
def get_resume(resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _detail(db, svc.get_owned_resume(db, user, resume_id))


@router.get("/{resume_id}/file", response_class=FileResponse)
def download_resume_file(resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Authenticated file access (files are stored outside any public/static directory)."""
    r = svc.get_owned_resume(db, user, resume_id)
    path = svc.file_path(r)
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File no longer available")
    media = "application/pdf" if r.file_type == "pdf" else \
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(path, media_type=media, filename=r.original_filename, content_disposition_type="inline",
                        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


@router.put("/{resume_id}", response_model=ResumeDetailOut)
def update_resume(resume_id: int, body: ResumeUpdate, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    r = svc.get_owned_resume(db, user, resume_id)
    if r.parsed is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "This resume has no parsed data to edit")
    data = body.model_dump(exclude_unset=True)
    for key in ("education", "experience", "internships", "projects"):
        if data.get(key) is not None:
            data[key] = [dict(x) for x in data[key]]
    return _detail(db, svc.update_resume(db, r, data))


@router.delete("/{resume_id}", response_model=Message)
def delete_resume(resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    svc.delete_resume(db, svc.get_owned_resume(db, user, resume_id))
    return Message(message="Resume deleted.")
