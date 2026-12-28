"""Structured resume parser: section detection + regex + skill dictionary.

Pipeline: raw text -> normalise -> detect section headers -> per-section structured
extraction (education, experience, internships, projects, certifications, achievements)
-> contact details via regex -> skills via the curated dictionary in ``ml.preprocessing``.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

import app.ml  # noqa: F401  (puts the top-level ml package on sys.path)
from ml.preprocessing.profile import (DATE_RANGE, LEVEL_NAMES, degrees_in, months_from_ranges,
                                      parse_date_ranges)
from ml.preprocessing.skills import extract_skills, skill_category
from ml.preprocessing.text import normalize_unicode

SECTION_ALIASES = {
    "summary": ["summary", "professional summary", "profile", "objective", "career objective", "about me", "about",
                "profile summary", "career summary"],
    "education": ["education", "academics", "academic background", "academic details", "educational qualifications",
                  "educational qualification", "qualifications", "academic qualifications", "education and training"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history",
                   "work history", "relevant experience", "industry experience"],
    "internships": ["internships", "internship", "internship experience", "internships and training", "training"],
    "projects": ["projects", "academic projects", "personal projects", "key projects", "project work",
                 "major projects", "selected projects", "projects undertaken"],
    "skills": ["skills", "technical skills", "core competencies", "skills and tools", "technologies", "tech stack",
               "key skills", "skill set", "skillset", "technical proficiency", "tools and technologies",
               "programming languages", "soft skills", "competencies"],
    "certifications": ["certifications", "certification", "certificates", "licenses and certifications",
                       "courses", "online courses", "courses and certifications", "certifications and courses"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments", "awards and achievements",
                     "achievements and awards", "extracurricular activities", "extra curricular activities",
                     "positions of responsibility", "co-curricular activities", "leadership"],
}
_HEADER_LOOKUP = {alias: key for key, aliases in SECTION_ALIASES.items() for alias in aliases}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<!\d)(\+?\d{1,3}[\s.-]?)?(\(?\d{2,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{3,5}(?!\d)")
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:linkedin\.com|github\.com|gitlab\.com|leetcode\.com|kaggle\.com)/[\w\-./]+", re.I)
YEAR_RE = re.compile(r"\b(19[5-9]\d|20\d\d)\b")
SCORE_RE = re.compile(r"(?:cgpa|gpa|sgpa|cpi)\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?)(?:\s*/\s*(\d{1,2}(?:\.\d)?))?|(\d{2}(?:\.\d{1,2})?)\s*%", re.I)
INSTITUTION_RE = re.compile(r"(university|institute|college|school|academy|vidyalaya|polytechnic|\biit\b|\bnit\b|\biiit\b|\bbits\b)", re.I)
BULLET_RE = re.compile(r"^\s*(?:[-*•▪◦●►‣]|\d{1,2}[.)])\s+")


@dataclass
class ParsedResume:
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    links: list[str] = field(default_factory=list)
    summary: str | None = None
    education: list[dict] = field(default_factory=list)
    experience: list[dict] = field(default_factory=list)
    internships: list[dict] = field(default_factory=list)
    projects: list[dict] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)
    skills: list[dict] = field(default_factory=list)  # {name, category}
    total_experience_months: int = 0
    internship_months: int = 0
    highest_degree: str | None = None
    sections_found: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


# ------------------------------------------------------------------ helpers

def _clean_lines(text: str) -> list[str]:
    text = normalize_unicode(text)
    out = []
    for ln in text.split("\n"):
        ln = re.sub(r"[ \t]+", " ", ln).strip()
        if ln:
            out.append(ln)
    return out


def _header_key(line: str) -> str | None:
    if len(line) > 50 or len(line.split()) > 6:
        return None
    norm = re.sub(r"[^a-z& ]", "", line.lower().replace("&", " and ")).strip()
    norm = re.sub(r"\s+", " ", norm)
    return _HEADER_LOOKUP.get(norm)


def split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for ln in lines:
        key = _header_key(ln.rstrip(":"))
        if key:
            current = key
            sections.setdefault(current, [])
            continue
        # "Skills: Python, SQL" style inline header
        m = re.match(r"^([A-Za-z &]{3,40}):\s*(.+)$", ln)
        if m and _header_key(m.group(1)) == "skills":
            sections.setdefault("skills", []).append(m.group(2))
            continue
        sections.setdefault(current, []).append(ln)
    return sections


def _strip_bullet(line: str) -> str:
    return BULLET_RE.sub("", line).strip()


def _is_bullet(line: str) -> bool:
    return bool(BULLET_RE.match(line))


def _fmt_ym(ym: tuple[int, int]) -> str:
    return f"{ym[0]:04d}-{ym[1]:02d}"


# ------------------------------------------------------------------ fields

def extract_name(lines: list[str], email: str | None) -> str | None:
    for ln in lines[:8]:
        cand = re.sub(r"\s*[|,].*$", "", ln).strip()
        if _header_key(cand) or "@" in cand or any(ch.isdigit() for ch in cand):
            continue
        words = cand.split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*", w) for w in words):
            if cand.lower() in {"curriculum vitae", "resume"}:
                continue
            return cand.title() if cand.isupper() else cand
    if email:  # fallback: derive from e-mail local part (e.g. aarav.sharma@)
        local = re.split(r"[0-9_]", email.split("@")[0])[0]
        parts = [p for p in local.split(".") if p.isalpha()]
        if len(parts) >= 2:
            return " ".join(p.capitalize() for p in parts)
    return None


def extract_phone(text: str) -> str | None:
    for m in PHONE_RE.finditer(text):
        raw = m.group(0).strip()
        digits = re.sub(r"\D", "", raw)
        if 10 <= len(digits) <= 13 and not YEAR_RE.fullmatch(raw) and not re.search(r"\d{4}\s*-\s*\d{4}", raw):
            return raw
    return None


def parse_education(lines: list[str]) -> list[dict]:
    entries: list[dict] = []
    cur: dict | None = None

    def flush():
        if cur and (cur.get("degree") or cur.get("institution")):
            entries.append(cur)

    for raw in lines:
        ln = _strip_bullet(raw)
        degs = degrees_in(ln)
        is_inst = bool(INSTITUTION_RE.search(ln))
        starts_new = bool(degs) and (cur is None or cur.get("degree")) or (is_inst and cur is not None and cur.get("institution"))
        if cur is None or starts_new:
            flush()
            cur = {"degree": None, "field": None, "institution": None, "year": None, "score": None, "level": 0}
        if degs and not cur["degree"]:
            name, level = max(degs, key=lambda d: d[1])
            cur["degree"], cur["level"] = name, level
            fm = re.search(r"\b(?:in|of)\s+([A-Z][A-Za-z &]+?)(?=\s*[,|(\-–]|\s+\d|$)", ln)
            if fm and not INSTITUTION_RE.search(fm.group(1)):
                cur["field"] = fm.group(1).strip()
        if is_inst and not cur["institution"]:
            seg = next((s.strip() for s in re.split(r"[|,–\-]\s", ln) if INSTITUTION_RE.search(s)), ln)
            cur["institution"] = YEAR_RE.sub("", seg).strip(" ,-()|")[:160]
        years = YEAR_RE.findall(ln)
        if years:
            cur["year"] = max(int(y) for y in years)
        sm = SCORE_RE.search(ln)
        if sm and not cur["score"]:
            cur["score"] = sm.group(0).strip()
    flush()
    return entries


def parse_experience(lines: list[str]) -> list[dict]:
    """Group lines into roles. A role begins at a line that contains a date range."""
    entries: list[dict] = []
    pending_title: list[str] = []
    cur: dict | None = None
    for raw in lines:
        ln = raw.strip()
        m = DATE_RANGE.search(ln)
        if m:
            if cur:
                entries.append(cur)
            heading = (ln[:m.start()] + " " + ln[m.end():]).strip(" |,-–()")
            title_parts = [p for p in [*pending_title, heading] if p]
            ranges = parse_date_ranges(m.group(0))
            cur = {"title": None, "company": None, "start": None, "end": None, "duration_months": 0,
                   "date_text": m.group(0), "description": []}
            if ranges:
                (s, e) = ranges[0]
                cur.update(start=_fmt_ym(s), end=_fmt_ym(e), duration_months=months_from_ranges(ranges))
                if re.search(r"present|current|now|date|ongoing", m.group(0), re.I):
                    cur["end"] = "Present"
            joined = " | ".join(title_parts)
            parts = [p.strip() for p in re.split(r"\s+(?:at|@)\s+|\s*[|,–]\s*|\s+-\s+", joined) if p.strip()]
            if parts:
                cur["title"] = parts[0][:160]
                if len(parts) > 1:
                    cur["company"] = parts[1][:160]
            pending_title = []
        elif cur is None or (not _is_bullet(raw) and len(ln.split()) <= 8 and not ln.endswith(".") and cur["description"]):
            # A short non-bullet line after a finished role is probably the next role's heading.
            pending_title.append(_strip_bullet(ln))
            if len(pending_title) > 2:
                pending_title = pending_title[-2:]
        else:
            if pending_title:
                cur["description"].extend(pending_title)
                pending_title = []
            cur["description"].append(_strip_bullet(ln))
    if cur:
        entries.append(cur)
    for e in entries:
        e["description"] = " ".join(e["description"])[:2000]
    return entries


def parse_projects(lines: list[str]) -> list[dict]:
    projects: list[dict] = []
    cur: dict | None = None
    for raw in lines:
        ln = _strip_bullet(raw)
        is_title = (not _is_bullet(raw) and len(ln.split()) <= 12 and not ln.endswith(".")) or cur is None
        if is_title:
            if cur:
                projects.append(cur)
            parts = re.split(r"\s[|:–-]\s", ln, maxsplit=1)
            name, rest = parts[0], (parts[1] if len(parts) > 1 else "")
            cur = {"name": name.strip()[:160], "description": rest.strip(), "technologies": []}
        else:
            cur["description"] = (cur["description"] + " " + ln).strip()
    if cur:
        projects.append(cur)
    for p in projects:
        p["technologies"] = extract_skills(f"{p['name']}\n{p['description']}", list_context=True)[:12]
        p["description"] = p["description"][:1500]
    return projects


def parse_list(lines: list[str]) -> list[str]:
    items: list[str] = []
    for raw in lines:
        ln = _strip_bullet(raw)
        if not ln:
            continue
        if items and not _is_bullet(raw) and ln[:1].islower():
            items[-1] = f"{items[-1]} {ln}"  # wrapped continuation line
        else:
            items.append(ln[:300])
    return items[:40]


# ------------------------------------------------------------------ main

def parse_resume_text(text: str) -> ParsedResume:
    lines = _clean_lines(text)
    full = "\n".join(lines)
    sections = split_sections(lines)
    res = ParsedResume(sections_found=[k for k in sections if k != "header"])

    emails = EMAIL_RE.findall(full)
    res.email = emails[0].lower() if emails else None
    res.phone = extract_phone("\n".join(sections.get("header", [])[:12]) or full) or extract_phone(full)
    res.links = list(dict.fromkeys(u if u.startswith("http") else f"https://{u}" for u in URL_RE.findall(full)))[:6]
    res.full_name = extract_name(lines, res.email)

    if sections.get("summary"):
        res.summary = " ".join(sections["summary"])[:1500]

    edu_lines = sections.get("education") or [ln for ln in lines if degrees_in(ln) and INSTITUTION_RE.search(ln)]
    res.education = parse_education(edu_lines)
    if res.education:
        top = max(res.education, key=lambda e: e.get("level", 0))
        res.highest_degree = top.get("degree") or LEVEL_NAMES[top.get("level", 0)]

    exp_entries = parse_experience(sections.get("experience", []))
    intern_entries = parse_experience(sections.get("internships", []))
    for e in list(exp_entries):
        if re.search(r"\bintern(ship)?\b|\btrainee\b", f"{e.get('title')} {e.get('company')}", re.I):
            exp_entries.remove(e)
            intern_entries.append(e)
    res.experience, res.internships = exp_entries, intern_entries

    def ranges_of(entries):
        rs = []
        for e in entries:
            rs.extend(parse_date_ranges(e.get("date_text", "")))
        return rs
    res.total_experience_months = months_from_ranges(ranges_of(exp_entries))
    res.internship_months = months_from_ranges(ranges_of(intern_entries))

    res.projects = parse_projects(sections.get("projects", []))
    res.certifications = parse_list(sections.get("certifications", []))
    res.achievements = parse_list(sections.get("achievements", []))

    skill_names = extract_skills("\n".join(sections.get("skills", [])), list_context=True)
    skill_names += [s for s in extract_skills(full) if s not in skill_names]
    res.skills = [{"name": s, "category": skill_category(s)} for s in skill_names]

    if not res.email:
        res.warnings.append("No e-mail address detected.")
    if not res.education:
        res.warnings.append("No education entries detected — please add them manually if needed.")
    if not res.skills:
        res.warnings.append("No known skills detected — you can add skills manually.")
    if not (res.experience or res.internships or res.projects):
        res.warnings.append("No experience, internships or projects detected.")
    return res
