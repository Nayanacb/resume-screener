"""SQLAlchemy ORM models. Every user-owned table carries a ``user_id`` FK used for ownership checks."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text,
                        UniqueConstraint, func)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=utcnow,
                                                 onupdate=utcnow, nullable=False)


class User(TimestampMixin, Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Incremented on password change / reset so that all previously issued JWTs become invalid.
    token_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    profile: Mapped["UserProfile"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    resumes: Mapped[list["Resume"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    matches: Mapped[list["MatchResult"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    bookmarks: Mapped[list["Bookmark"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class UserProfile(TimestampMixin, Base):
    __tablename__ = "user_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    headline: Mapped[str | None] = mapped_column(String(160))
    phone: Mapped[str | None] = mapped_column(String(32))
    location: Mapped[str | None] = mapped_column(String(120))
    bio: Mapped[str | None] = mapped_column(Text)
    desired_role: Mapped[str | None] = mapped_column(String(120))
    linkedin_url: Mapped[str | None] = mapped_column(String(255))
    github_url: Mapped[str | None] = mapped_column(String(255))
    user: Mapped[User] = relationship(back_populates="profile")


class Resume(TimestampMixin, Base):
    """One uploaded file. Re-uploading creates a new row in the same ``lineage_id`` with version+1."""
    __tablename__ = "resumes"
    __table_args__ = (UniqueConstraint("user_id", "lineage_id", "version", name="uq_resume_version"),
                      Index("ix_resumes_user_created", "user_id", "created_at"))
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    lineage_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(80), nullable=False)  # random name, never exposed
    file_type: Mapped[str] = mapped_column(String(10), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="parsed")  # parsed | failed
    parse_error: Mapped[str | None] = mapped_column(Text)
    raw_text: Mapped[str | None] = mapped_column(Text)
    page_count: Mapped[int | None] = mapped_column(Integer)
    parse_ms: Mapped[int | None] = mapped_column(Integer)

    user: Mapped[User] = relationship(back_populates="resumes")
    parsed: Mapped["ParsedResumeData"] = relationship(back_populates="resume", uselist=False, cascade="all, delete-orphan")
    skills: Mapped[list["ResumeSkill"]] = relationship(back_populates="resume", cascade="all, delete-orphan",
                                                      order_by="ResumeSkill.id")
    matches: Mapped[list["MatchResult"]] = relationship(back_populates="resume", cascade="all, delete-orphan")


class ParsedResumeData(TimestampMixin, Base):
    __tablename__ = "parsed_resume_data"
    id: Mapped[int] = mapped_column(primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), unique=True, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(160))
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(40))
    summary: Mapped[str | None] = mapped_column(Text)
    education: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    experience: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    internships: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    projects: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    certifications: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    achievements: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    links: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    total_experience_months: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    internship_months: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    highest_degree: Mapped[str | None] = mapped_column(String(60))
    # Immutable snapshot of what the parser originally extracted (kept even after manual edits).
    original_extraction: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    is_edited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resume: Mapped[Resume] = relationship(back_populates="parsed")


class ResumeSkill(Base):
    __tablename__ = "resume_skills"
    __table_args__ = (UniqueConstraint("resume_id", "name", name="uq_resume_skill"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(60), nullable=False, default="Other")
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="parsed")  # parsed | manual
    resume: Mapped[Resume] = relationship(back_populates="skills")


class JobPosting(TimestampMixin, Base):
    __tablename__ = "job_postings"
    __table_args__ = (CheckConstraint("experience_min >= 0", name="ck_job_exp_min"),
                      Index("ix_jobs_active_type", "is_active", "employment_type"))
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    company: Mapped[str] = mapped_column(String(160), nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    employment_type: Mapped[str] = mapped_column(String(40), nullable=False)
    experience_min: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    experience_max: Mapped[float | None] = mapped_column(Float)
    experience_level: Mapped[str] = mapped_column(String(40), nullable=False, default="Mid")
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    apply_url: Mapped[str | None] = mapped_column(String(500))
    source: Mapped[str] = mapped_column(String(60), nullable=False, default="manual")
    external_id: Mapped[str | None] = mapped_column(String(120))
    is_sample: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    skills: Mapped[list["JobSkill"]] = relationship(back_populates="job", cascade="all, delete-orphan", order_by="JobSkill.id")


class JobSkill(Base):
    __tablename__ = "job_skills"
    __table_args__ = (UniqueConstraint("job_id", "name", name="uq_job_skill"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("job_postings.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    job: Mapped[JobPosting] = relationship(back_populates="skills")


class MatchResult(Base):
    __tablename__ = "match_results"
    __table_args__ = (Index("ix_match_user_created", "user_id", "created_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=False)
    job_posting_id: Mapped[int | None] = mapped_column(ForeignKey("job_postings.id", ondelete="SET NULL"), index=True)
    job_title: Mapped[str | None] = mapped_column(String(160))
    company: Mapped[str | None] = mapped_column(String(160))
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_score: Mapped[float | None] = mapped_column(Float)
    experience_score: Mapped[float | None] = mapped_column(Float)
    education_score: Mapped[float | None] = mapped_column(Float)
    method: Mapped[str] = mapped_column(String(120), nullable=False)
    analysis: Mapped[dict] = mapped_column(JSONType, nullable=False, default=dict)  # strengths, suggestions, explanation...
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=utcnow, nullable=False)

    user: Mapped[User] = relationship(back_populates="matches")
    resume: Mapped[Resume] = relationship(back_populates="matches")
    skill_breakdown: Mapped[list["MatchSkillBreakdown"]] = relationship(back_populates="match", cascade="all, delete-orphan",
                                                                       order_by="MatchSkillBreakdown.id")


class MatchSkillBreakdown(Base):
    __tablename__ = "match_skill_breakdown"
    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("match_results.id", ondelete="CASCADE"), index=True, nullable=False)
    skill: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False)  # matched | partial | missing
    importance: Mapped[str] = mapped_column(String(10), nullable=False)  # required | preferred
    matched_with: Mapped[str | None] = mapped_column(String(80))
    match: Mapped[MatchResult] = relationship(back_populates="skill_breakdown")


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "job_id", name="uq_bookmark"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    job_id: Mapped[int] = mapped_column(ForeignKey("job_postings.id", ondelete="CASCADE"), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=utcnow, nullable=False)
    user: Mapped[User] = relationship(back_populates="bookmarks")
    job: Mapped[JobPosting] = relationship()


class _TokenMixin:
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)  # SHA-256 of the token; raw token never stored
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=utcnow, nullable=False)


class EmailVerificationToken(_TokenMixin, Base):
    __tablename__ = "email_verification_tokens"


class PasswordResetToken(_TokenMixin, Base):
    __tablename__ = "password_reset_tokens"


class RevokedToken(Base):
    """JWT IDs revoked via logout (rows can be purged after ``expires_at``)."""
    __tablename__ = "revoked_tokens"
    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
