"""Pydantic request/response schemas. Response models never include password hashes or file paths."""
from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, field_validator, model_validator


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Message(BaseModel):
    message: str


def _check_password(v: str) -> str:
    if len(v) < 8:
        raise ValueError("Password must be at least 8 characters")
    if len(v) > 128:
        raise ValueError("Password must be at most 128 characters")
    if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
        raise ValueError("Password must contain at least one letter and one number")
    return v


# ---------------------------------------------------------------- auth
class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str
    confirm_password: str

    @field_validator("full_name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not re.fullmatch(r"[^\d<>{}@]{2,120}", v):
            raise ValueError("Please enter a valid name")
        return v

    @field_validator("password")
    @classmethod
    def _pw(cls, v: str) -> str:
        return _check_password(v)

    @model_validator(mode="after")
    def _match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class EmailIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str
    confirm_password: str

    @field_validator("password")
    @classmethod
    def _pw(cls, v):
        return _check_password(v)

    @model_validator(mode="after")
    def _match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str
    confirm_password: str

    @field_validator("new_password")
    @classmethod
    def _pw(cls, v):
        return _check_password(v)

    @model_validator(mode="after")
    def _match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class DeleteAccountIn(BaseModel):
    password: str = Field(min_length=1, max_length=128)


class AuthFlowOut(BaseModel):
    """Response for flows that would normally send an e-mail."""
    message: str
    email_sent: bool
    dev_mode: bool = False
    dev_token: str | None = None  # only present in development console mode
    dev_link: str | None = None


class ProfileOut(ORM):
    headline: str | None = None
    phone: str | None = None
    location: str | None = None
    bio: str | None = None
    desired_role: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None


class UserOut(ORM):
    id: int
    email: EmailStr
    full_name: str
    is_verified: bool
    is_admin: bool
    created_at: datetime
    profile: ProfileOut | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserOut


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    headline: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=32)
    location: str | None = Field(default=None, max_length=120)
    bio: str | None = Field(default=None, max_length=2000)
    desired_role: str | None = Field(default=None, max_length=120)
    linkedin_url: HttpUrl | None = None
    github_url: HttpUrl | None = None

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        if v and not re.fullmatch(r"[+\d\s().-]{7,32}", v):
            raise ValueError("Invalid phone number")
        return v

    @field_validator("linkedin_url", "github_url", mode="before")
    @classmethod
    def _empty(cls, v):
        return v or None


# ---------------------------------------------------------------- resumes
class EducationItem(BaseModel):
    degree: str | None = Field(default=None, max_length=120)
    field: str | None = Field(default=None, max_length=160)
    institution: str | None = Field(default=None, max_length=200)
    year: int | None = Field(default=None, ge=1950, le=2100)
    score: str | None = Field(default=None, max_length=40)
    level: int = Field(default=0, ge=0, le=4)


class ExperienceItem(BaseModel):
    title: str | None = Field(default=None, max_length=160)
    company: str | None = Field(default=None, max_length=160)
    start: str | None = Field(default=None, max_length=20)
    end: str | None = Field(default=None, max_length=20)
    duration_months: int = Field(default=0, ge=0, le=720)
    date_text: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=4000)


class ProjectItem(BaseModel):
    name: str = Field(max_length=160)
    description: str | None = Field(default=None, max_length=3000)
    technologies: list[str] = Field(default_factory=list, max_length=30)


class SkillOut(ORM):
    name: str
    category: str
    source: str


class ParsedDataOut(ORM):
    full_name: str | None
    email: str | None
    phone: str | None
    summary: str | None
    education: list[dict]
    experience: list[dict]
    internships: list[dict]
    projects: list[dict]
    certifications: list[str]
    achievements: list[str]
    links: list[str]
    total_experience_months: int
    internship_months: int
    highest_degree: str | None
    is_edited: bool
    edited_at: datetime | None


class ResumeSummaryOut(ORM):
    id: int
    lineage_id: str
    version: int
    title: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    parse_error: str | None
    page_count: int | None
    parse_ms: int | None
    created_at: datetime
    updated_at: datetime
    skill_count: int = 0
    best_score: float | None = None
    match_count: int = 0


class ResumeDetailOut(ResumeSummaryOut):
    parsed: ParsedDataOut | None
    skills: list[SkillOut]
    warnings: list[str] = []
    text_preview: str | None = None


class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    full_name: str | None = Field(default=None, max_length=160)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=40)
    summary: str | None = Field(default=None, max_length=3000)
    education: list[EducationItem] | None = Field(default=None, max_length=20)
    experience: list[ExperienceItem] | None = Field(default=None, max_length=30)
    internships: list[ExperienceItem] | None = Field(default=None, max_length=30)
    projects: list[ProjectItem] | None = Field(default=None, max_length=40)
    certifications: list[str] | None = Field(default=None, max_length=60)
    achievements: list[str] | None = Field(default=None, max_length=60)
    skills: list[str] | None = Field(default=None, max_length=150)


# ---------------------------------------------------------------- jobs
class JobOut(ORM):
    id: int
    title: str
    company: str
    location: str
    employment_type: str
    experience_min: float
    experience_max: float | None
    experience_level: str
    summary: str
    apply_url: str | None
    source: str
    is_sample: bool
    created_at: datetime
    required_skills: list[str] = []
    preferred_skills: list[str] = []
    is_bookmarked: bool = False
    match_score: float | None = None


class JobDetailOut(JobOut):
    description: str


class JobListOut(BaseModel):
    items: list[JobOut]
    total: int
    page: int
    page_size: int


class RecommendedJobOut(JobOut):
    match_score: float
    skill_score: float | None
    matched_skills: list[str]
    missing_skills: list[str]


class RecommendationsOut(BaseModel):
    resume_id: int | None
    resume_title: str | None
    method: str | None
    items: list[RecommendedJobOut]
    total: int


class JobIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    company: str = Field(min_length=1, max_length=160)
    location: str = Field(min_length=1, max_length=160)
    employment_type: str = Field(pattern=r"^(Full-time|Part-time|Internship|Contract|Temporary)$")
    experience_min: float = Field(default=0, ge=0, le=40)
    experience_max: float | None = Field(default=None, ge=0, le=50)
    experience_level: str = Field(default="Mid", max_length=40)
    summary: str = Field(default="", max_length=600)
    description: str = Field(min_length=30, max_length=20000)
    apply_url: HttpUrl | None = None
    required_skills: list[str] | None = None
    preferred_skills: list[str] | None = None
    is_sample: bool = False
    is_active: bool = True


# ---------------------------------------------------------------- matching
class AnalyzeIn(BaseModel):
    resume_id: int
    job_description: str | None = Field(default=None, max_length=20000)
    job_title: str | None = Field(default=None, max_length=160)
    company: str | None = Field(default=None, max_length=160)
    job_id: int | None = None  # analyse against a stored job posting instead of pasted text

    @model_validator(mode="after")
    def _need_jd(self):
        if not self.job_id and (not self.job_description or len(self.job_description.split()) < 15):
            raise ValueError("Please paste a job description of at least 15 words")
        return self


class SkillBreakdownOut(ORM):
    skill: str
    status: str
    importance: str
    matched_with: str | None


class MatchSummaryOut(ORM):
    id: int
    resume_id: int
    resume_title: str | None = None
    resume_version: int | None = None
    job_posting_id: int | None
    job_title: str | None
    company: str | None
    overall_score: float
    semantic_score: float
    skill_score: float | None
    experience_score: float | None
    education_score: float | None
    created_at: datetime


class MatchDetailOut(MatchSummaryOut):
    job_description: str
    method: str
    duration_ms: int | None
    matched_skills: list[str]
    partial_skills: list[dict]
    missing_skills: list[str]
    skill_breakdown: list[SkillBreakdownOut]
    strengths: list[str]
    improvements: list[str]
    suggestions: list[str]
    explanation: list[str]
    weights: dict
    effective_weights: dict
    details: dict
    embedding_similarity: float | None = None
    tfidf_similarity: float | None = None


class MatchListOut(BaseModel):
    items: list[MatchSummaryOut]
    total: int
