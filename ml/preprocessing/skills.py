"""Skill extraction and normalisation."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from .skills_taxonomy import LIST_ONLY_ALIASES, SKILL_BY_NAME, SKILLS, SkillDef
from .text import normalize_unicode

_BOUNDARY_L = r"(?<![A-Za-z0-9+#])(?<![A-Za-z0-9]\.)"
_BOUNDARY_R = r"(?![A-Za-z0-9+#]|\.[A-Za-z0-9])"


@dataclass(frozen=True)
class _Pattern:
    regex: re.Pattern
    skill: SkillDef
    list_only: bool


# Context where a term is NOT the skill (e.g. "Electronics and Communication Engineering" is a degree).
_NEGATIVE_FOLLOW = {
    "Communication": r"(?!\s+(?:engineering|systems?|protocols?|networks?|technology))",
    "Leadership": r"(?!\s+(?:principles))",
    "Cybersecurity": r"(?!\s+(?:clearance|deposit|guard))",
}


@lru_cache(maxsize=1)
def _patterns() -> list[_Pattern]:
    pats: list[_Pattern] = []
    for s in SKILLS:
        ci_terms = {s.name.lower(), *[a.lower() for a in s.aliases]}
        # Single-letter canonical names (C, R) and "Go" are only matched case-sensitively.
        if s.cs_aliases:
            ci_terms.discard(s.name.lower())
        for term in sorted(ci_terms, key=len, reverse=True):
            body = re.escape(term).replace(r"\ ", r"[\s\-]+")
            pats.append(_Pattern(re.compile(_BOUNDARY_L + body + _BOUNDARY_R + _NEGATIVE_FOLLOW.get(s.name, ""),
                                            re.IGNORECASE), s,
                                 term in LIST_ONLY_ALIASES))
        for term in s.cs_aliases:
            # Case-sensitive alias, and it must not be followed by things like "C-level" or "Go to".
            pats.append(_Pattern(re.compile(_BOUNDARY_L + re.escape(term) + r"(?![A-Za-z0-9+#\-]|\s+(?:to|ahead|for|on|and get)\b)"), s, True))
    return pats


_LIST_HINT = re.compile(r"(skills?|technologies|tech stack|tools|languages|frameworks|proficient in|"
                        r"familiar with|knowledge of|experience (?:with|in)|stack)\s*[:\-]", re.IGNORECASE)


def _is_list_context(line: str) -> bool:
    """A line looks like an enumeration (comma/pipe separated or labelled skills list)."""
    if _LIST_HINT.search(line):
        return True
    seps = line.count(",") + line.count("|") + line.count("/") + line.count(";")
    words = len(line.split())
    return seps >= 2 and words <= 3 * (seps + 1)


def canonicalize(skill: str) -> str | None:
    """Map a free-text skill to its canonical dictionary name (None if unknown)."""
    if not skill:
        return None
    s = skill.strip()
    found = extract_skills(s, list_context=True)
    if found and len(found) == 1:
        return found[0]
    direct = SKILL_BY_NAME.get(s.lower())
    return direct.name if direct else None


def normalize_skill_list(skills: list[str]) -> list[str]:
    """Canonicalise user-supplied skills; keep unknown ones (title-cased) so nothing is silently lost."""
    seen: dict[str, str] = {}
    for raw in skills:
        raw = (raw or "").strip()
        if not raw or len(raw) > 60:
            continue
        canon = canonicalize(raw) or raw
        seen.setdefault(canon.lower(), canon)
    return list(seen.values())


def extract_skills(text: str, *, list_context: bool | None = None) -> list[str]:
    """Return canonical skill names mentioned in ``text`` (ordered by first appearance).

    ``list_context``: force-enable ambiguous short aliases (True), disable them (False),
    or decide per line (None) based on whether the line looks like a skills list.
    """
    if not text:
        return []
    text = normalize_unicode(text)
    hits: dict[str, int] = {}
    for line_offset, line in _iter_lines(text):
        allow_ambiguous = list_context if list_context is not None else _is_list_context(line)
        for p in _patterns():
            for m in p.regex.finditer(line):
                if p.list_only and not allow_ambiguous:
                    tok = m.group(0)
                    # Case-sensitive names (Go, R, C) are accepted in prose when they sit in an enumeration
                    # such as "in Go, Kubernetes and Terraform" or "C and C++".
                    before, after = line[max(0, m.start() - 12):m.start()], line[m.end():m.end() + 6]
                    if p.regex.flags & re.IGNORECASE == 0 and (
                            re.search(r"(\bin|\bwith|\busing|\band|,|/)\s*$", before) and re.match(r"\s*(,|/|\band\b|\bor\b|[.;)]|$)", after)
                            or re.search(r"(,|/)\s*$", before)):
                        pass
                    # Upper-case acronyms (e.g. "ML", "NLP") are trusted in prose, except "CV" (=résumé).
                    elif not (tok.isupper() and len(tok) >= 2 and tok not in {"CV", "PY", "SH", "ELK"}):
                        continue
                pos = line_offset + m.start()
                if p.skill.name not in hits or pos < hits[p.skill.name]:
                    hits[p.skill.name] = pos
    return [name for name, _ in sorted(hits.items(), key=lambda kv: kv[1])]


def _iter_lines(text: str):
    offset = 0
    for line in text.split("\n"):
        yield offset, line
        offset += len(line) + 1


def skill_category(name: str) -> str:
    d = SKILL_BY_NAME.get(name.lower())
    return d.category if d else "Other"


def skill_family(name: str) -> str | None:
    d = SKILL_BY_NAME.get(name.lower())
    return d.family if d else None


_PREFERRED_HDR = re.compile(r"(nice[\s-]to[\s-]have|preferred|bonus|good to have|plus points?|desirable|optional|"
                            r"would be a plus|is a plus|advantage)", re.IGNORECASE)
_REQUIRED_HDR = re.compile(r"(requirements?|required|must[\s-]have|qualifications?|what you.ll need|"
                           r"you have|you bring|skills|responsibilities|who you are)", re.IGNORECASE)


def extract_job_skills(job_text: str) -> dict[str, str]:
    """Extract skills from a job description and tag each as 'required' or 'preferred'.

    A skill is 'preferred' when it only appears in lines / sections signalled as optional
    ("nice to have", "preferred", "bonus", "... is a plus"). Otherwise it's 'required'.
    """
    text = normalize_unicode(job_text or "")
    importance: dict[str, str] = {}
    in_preferred_section = False
    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        is_header = len(stripped) < 60 and (stripped.endswith(":") or stripped.isupper() or stripped.startswith("#"))
        if is_header:
            if _PREFERRED_HDR.search(stripped):
                in_preferred_section = True
            elif _REQUIRED_HDR.search(stripped):
                in_preferred_section = False
        # Split the line into sentences; within a sentence, text after a "nice to have"/"preferred"
        # marker is optional, while "X is a plus" marks the whole sentence as optional.
        for sentence in re.split(r"(?<=[.;!?])\s+", stripped):
            if in_preferred_section:
                segments = [(sentence, "preferred")]
            else:
                m = _PREFERRED_HDR.search(sentence)
                if not m:
                    segments = [(sentence, "required")]
                elif re.search(r"(is|are|would be) (a )?(plus|bonus|advantage)", sentence, re.I):
                    segments = [(sentence, "preferred")]
                else:
                    segments = [(sentence[:m.start()], "required"), (sentence[m.start():], "preferred")]
            for seg, level in segments:
                for skill in extract_skills(seg):
                    if importance.get(skill) != "required":
                        importance[skill] = level
    return importance
