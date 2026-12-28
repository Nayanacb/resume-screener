"""Extraction of experience & education signals shared by the parser and the matcher."""
from __future__ import annotations

import re
from datetime import date

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
MONTHS.update({"sept": 9})

_MONTH_RE = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_DATE = rf"(?:{_MONTH_RE}\.?\s*,?\s*(\d{{4}})|(\d{{1,2}})\s*[/\-.]\s*(\d{{4}})|(\d{{4}}))"
_PRESENT = r"(present|current|now|till date|to date|ongoing)"
DATE_RANGE = re.compile(rf"{_DATE}\s*(?:-|to|until|–|—)+\s*(?:{_DATE}|{_PRESENT})", re.IGNORECASE)

# ---------------------------------------------------------------- experience

def _to_ym(groups: tuple, today: date) -> tuple[int, int] | None:
    mon, y1, mnum, y2, yonly = groups
    if y1:
        return int(y1), MONTHS.get(mon.lower()[:3], 1)
    if y2:
        m = int(mnum)
        return (int(y2), m) if 1 <= m <= 12 else (int(y2), 1)
    if yonly:
        return int(yonly), 1
    return None


def parse_date_ranges(text: str, today: date | None = None) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    today = today or date.today()
    ranges = []
    for m in DATE_RANGE.finditer(text or ""):
        g = m.groups()
        start = _to_ym(g[0:5], today)
        if g[10]:
            end = (today.year, today.month)
        else:
            end = _to_ym(g[5:10], today)
        if not start or not end:
            continue
        if not (1950 <= start[0] <= today.year + 1) or not (1950 <= end[0] <= today.year + 6):
            continue
        # Bare year ranges ("2019 - 2021") end at December of the end year
        if g[9] and not g[5] and not g[7]:
            end = (end[0], 12)
        end = min(end, (today.year, today.month))
        if end < start:
            continue
        ranges.append((start, end))
    return ranges


def months_from_ranges(ranges) -> int:
    """Total months covered, merging overlapping periods."""
    if not ranges:
        return 0
    spans = sorted((s[0] * 12 + s[1] - 1, e[0] * 12 + e[1]) for s, e in ranges)
    total, cur_s, cur_e = 0, *spans[0]
    for s, e in spans[1:]:
        if s <= cur_e:
            cur_e = max(cur_e, e)
        else:
            total += cur_e - cur_s
            cur_s, cur_e = s, e
    total += cur_e - cur_s
    return max(0, total)


_EXPLICIT_YEARS = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:\w+\s+){0,3}?experience", re.IGNORECASE)


def explicit_years(text: str) -> float | None:
    vals = [float(m.group(1)) for m in _EXPLICIT_YEARS.finditer(text or "") if float(m.group(1)) <= 45]
    return max(vals) if vals else None


_JD_YEARS = re.compile(
    r"(\d{1,2})\s*(?:\+|plus)?\s*(?:(?:-|to|–)\s*(\d{1,2})\s*)?(?:\+\s*)?(?:years?|yrs?)",
    re.IGNORECASE)
_FRESHER = re.compile(r"\b(fresher|freshers|entry[\s-]level|new grad(?:uate)?s?|no experience required|0\s*(?:-|to)\s*1\s*years?|graduating|final[\s-]year students?|internship)\b", re.IGNORECASE)


def required_experience(job_text: str) -> tuple[float | None, float | None]:
    """Return (min_years, max_years) required by a job description, if stated."""
    text = job_text or ""
    best: tuple[float, float | None] | None = None
    for m in _JD_YEARS.finditer(text):
        window = text[max(0, m.start() - 60): m.end() + 60].lower()
        if "experience" not in window and "exp" not in window:
            continue
        lo = float(m.group(1))
        hi = float(m.group(2)) if m.group(2) else None
        if lo > 30:
            continue
        if best is None or lo > best[0]:
            best = (lo, hi)
    if best:
        return best
    if _FRESHER.search(text):
        return 0.0, 1.0
    return None, None


# ---------------------------------------------------------------- education
# Level: 1 = diploma / 12th, 2 = bachelor, 3 = master, 4 = doctorate
DEGREE_PATTERNS: list[tuple[re.Pattern, str, int]] = [
    (re.compile(r"\b(ph\.?\s?d|doctor of philosophy|doctorate)\b", re.I), "PhD", 4),
    (re.compile(r"\b(m\.?\s?tech|master of technology)\b", re.I), "M.Tech", 3),
    (re.compile(r"\b(m\.?\s?e\.|master of engineering)\b", re.I), "M.E.", 3),
    (re.compile(r"\b(m\.?\s?s\.?|m\.?sc|master of science|ms in|msc in)\b(?!\s*(office|excel|word))", re.I), "M.Sc / MS", 3),
    (re.compile(r"\b(mba|master of business administration|pgdm)\b", re.I), "MBA", 3),
    (re.compile(r"\b(mca|master of computer applications)\b", re.I), "MCA", 3),
    (re.compile(r"\b(master'?s(?: degree)?|masters|post[\s-]?graduate)\b", re.I), "Master's", 3),
    (re.compile(r"\b(b\.?\s?tech|bachelor of technology)\b", re.I), "B.Tech", 2),
    (re.compile(r"\b(b\.?\s?e\.|bachelor of engineering)\b", re.I), "B.E.", 2),
    (re.compile(r"\b(b\.?\s?sc|bachelor of science|b\.s\.|bs in)\b", re.I), "B.Sc / BS", 2),
    (re.compile(r"\b(bca|bachelor of computer applications)\b", re.I), "BCA", 2),
    (re.compile(r"\b(b\.?\s?com|bachelor of commerce)\b", re.I), "B.Com", 2),
    (re.compile(r"\b(b\.?\s?a\.|bachelor of arts|bba|bachelor of business)\b", re.I), "B.A. / BBA", 2),
    (re.compile(r"\b(bachelor'?s(?: degree)?|bachelors|undergraduate degree|graduate degree|graduation|degree in)\b", re.I), "Bachelor's", 2),
    (re.compile(r"\b(diploma|polytechnic)\b", re.I), "Diploma", 1),
    (re.compile(r"\b(higher secondary|class xii|12th|hsc|intermediate|senior secondary)\b", re.I), "Higher Secondary", 1),
]

LEVEL_NAMES = {0: "Not specified", 1: "Diploma / Secondary", 2: "Bachelor's", 3: "Master's", 4: "Doctorate"}

FIELD_KEYWORDS = {
    "computer science": ["computer science", "cse", "computer engineering", "information technology", "it ", "software engineering",
                         "computer applications", "comp sci", "computing"],
    "electronics": ["electronics", "ece", "electrical", "eee", "communication engineering", "instrumentation"],
    "mechanical": ["mechanical", "production engineering", "manufacturing"],
    "civil": ["civil engineering", "civil"],
    "data science": ["data science", "statistics", "mathematics", "applied math", "artificial intelligence", "machine learning"],
    "business": ["business", "management", "commerce", "economics", "finance", "marketing"],
    "design": ["design", "hci", "human-computer interaction", "fine arts"],
}
RELATED_FIELDS = {
    "computer science": {"data science", "electronics"},
    "data science": {"computer science"},
    "electronics": {"computer science"},
}


def degrees_in(text: str) -> list[tuple[str, int]]:
    found: dict[str, int] = {}
    for pat, name, level in DEGREE_PATTERNS:
        if pat.search(text or ""):
            found[name] = level
    return list(found.items())


def highest_degree_level(text: str) -> int:
    return max((lvl for _, lvl in degrees_in(text)), default=0)


def fields_in(text: str) -> set[str]:
    low = f" {(text or '').lower()} "
    return {f for f, kws in FIELD_KEYWORDS.items() if any(k in low for k in kws)}


def required_education(job_text: str) -> tuple[int, set[str]]:
    """Minimum degree level and fields of study mentioned in the job description."""
    text = job_text or ""
    lines = [ln for ln in text.split("\n") if re.search(r"degree|bachelor|master|b\.?tech|m\.?tech|ph\.?d|graduat|diploma|b\.?e\b|education|qualification|mca|bca", ln, re.I)]
    scope = "\n".join(lines)
    levels = [lvl for _, lvl in degrees_in(scope) if lvl >= 1]
    # "Bachelor's or Master's" => minimum is the lowest mentioned
    level = min(levels) if levels else 0
    return level, fields_in(scope)
