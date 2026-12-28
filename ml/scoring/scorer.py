"""Hybrid, explainable resume <-> job matching engine.

Final score (0-100) = Σ weight_i × component_i over four components:

  semantic   : text similarity (sentence-embedding cosine blended with TF-IDF cosine)
  skills     : weighted coverage of skills required by the job
  experience : candidate years vs. years requested
  education  : candidate degree level / field vs. what the job asks for

Weights are configurable and must sum to 100. If the job description does not state a
requirement for a component (e.g. no experience requirement), that component is marked
"not applicable" and its weight is redistributed proportionally across the remaining
components, so missing information neither inflates nor deflates the score.

The score is a heuristic similarity measure, NOT a calibrated probability of being hired.
"""
from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass, field

import numpy as np

from ..embeddings.encoder import cosine_matrix, get_encoder
from ..preprocessing.profile import (LEVEL_NAMES, RELATED_FIELDS, explicit_years, fields_in,
                                     highest_degree_level, required_education, required_experience)
from ..preprocessing.skills import extract_job_skills, extract_skills, skill_family
from ..preprocessing.skills_taxonomy import IMPLIES
from ..preprocessing.text import clean_text, is_meaningful
from .tfidf import tfidf_similarity_matrix

DEFAULT_WEIGHTS = {"semantic": 35.0, "skills": 40.0, "experience": 15.0, "education": 10.0}

# Calibration ranges used to map raw cosine similarities onto 0..1. Raw cosines between a
# resume and an unrelated job are rarely 0, and between a resume and a strongly related job
# rarely 1. TF-IDF bounds come from the bundled evaluation set (relevant pairs: median cosine
# ~0.10, 90th pct ~0.23; non-relevant: 90th pct ~0.03). The embedding bounds are typical values
# for all-MiniLM-L6-v2 and have NOT been re-calibrated on this dataset (see docs/ML_METHODOLOGY.md).
EMB_LOW, EMB_HIGH = 0.15, 0.70
TFIDF_LOW, TFIDF_HIGH = 0.01, 0.18
EMB_BLEND = 0.65  # share of embedding similarity inside the semantic component


def load_weights() -> dict[str, float]:
    """Weights from MATCH_WEIGHTS env var ("semantic=35,skills=40,experience=15,education=10")."""
    raw = os.getenv("MATCH_WEIGHTS")
    if not raw:
        return dict(DEFAULT_WEIGHTS)
    w = dict(DEFAULT_WEIGHTS)
    for part in raw.split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            if k.strip() in w:
                w[k.strip()] = float(v)
    validate_weights(w)
    return w


def validate_weights(w: dict[str, float]) -> None:
    if set(w) != set(DEFAULT_WEIGHTS):
        raise ValueError(f"weights must have keys {sorted(DEFAULT_WEIGHTS)}")
    if any(v < 0 for v in w.values()) or abs(sum(w.values()) - 100.0) > 1e-6:
        raise ValueError("weights must be non-negative and sum to 100")


@dataclass
class ResumeProfile:
    text: str
    skills: list[str] = field(default_factory=list)
    experience_months: int | None = None
    internship_months: int = 0
    degree_text: str = ""  # free text describing education entries


@dataclass
class JobProfile:
    description: str
    title: str = ""
    skills: dict[str, str] | None = None  # canonical skill -> "required" | "preferred"
    min_years: float | None = None
    max_years: float | None = None


@dataclass
class SkillItem:
    skill: str
    status: str  # matched | partial | missing
    importance: str  # required | preferred
    matched_with: str | None = None


@dataclass
class MatchOutput:
    overall_score: float
    semantic_score: float
    embedding_similarity: float | None
    tfidf_similarity: float
    skill_score: float | None
    experience_score: float | None
    education_score: float | None
    matched_skills: list[str]
    partial_skills: list[dict]
    missing_skills: list[str]
    skill_breakdown: list[SkillItem]
    strengths: list[str]
    improvements: list[str]
    suggestions: list[str]
    explanation: list[str]
    weights: dict[str, float]
    effective_weights: dict[str, float]
    method: str
    details: dict

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def _scale(x: float, lo: float, hi: float) -> float:
    return float(np.clip((x - lo) / (hi - lo), 0.0, 1.0))


def _chunks(text: str, max_words: int = 120, limit: int = 16) -> list[str]:
    """Split text into paragraph-ish chunks so long documents fit the encoder window."""
    parts = [p.strip() for p in re.split(r"\n+", text) if p.strip()]
    chunks, cur = [], []
    for p in parts:
        cur.append(p)
        if sum(len(c.split()) for c in cur) >= max_words:
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    chunks = [c for c in chunks if len(c.split()) >= 3] or [text]
    return chunks[:limit]


class MatchEngine:
    def __init__(self, weights: dict[str, float] | None = None, use_embeddings: bool = True):
        self.weights = weights or load_weights()
        validate_weights(self.weights)
        self.use_embeddings = use_embeddings

    # ------------------------------------------------------------- text similarity
    def text_similarities(self, resume_text: str, job_texts: list[str]) -> tuple[list[float | None], list[float], str]:
        tfidf = tfidf_similarity_matrix([resume_text], job_texts)[0].tolist()
        enc = get_encoder() if self.use_embeddings else None
        if enc is None:
            return [None] * len(job_texts), tfidf, "tfidf"
        r_chunks = _chunks(clean_text(resume_text, lowercase=False))
        r_vecs = enc.encode(r_chunks)
        emb = []
        for jt in job_texts:
            j_chunks = _chunks(clean_text(jt, lowercase=False), max_words=60, limit=10)
            sims = cosine_matrix(enc.encode(j_chunks), r_vecs)  # job chunk x resume chunk
            # coverage: how well is each part of the job description reflected somewhere in the resume
            emb.append(float(sims.max(axis=1).mean()))
        return emb, tfidf, f"embeddings+tfidf ({enc.model_name})"

    # ------------------------------------------------------------- public API
    def match(self, resume: ResumeProfile, job: JobProfile) -> MatchOutput:
        return self.match_many(resume, [job])[0]

    def match_many(self, resume: ResumeProfile, jobs: list[JobProfile]) -> list[MatchOutput]:
        if not jobs:
            return []
        if not is_meaningful(resume.text):
            raise ValueError("Resume text is empty or too short to analyse")
        texts = [f"{j.title}\n{j.description}" if j.title else j.description for j in jobs]
        for t in texts:
            if not is_meaningful(t):
                raise ValueError("Job description is empty or too short to analyse")
        emb, tfidf, method = self.text_similarities(resume.text, texts)
        resume_skills = list(dict.fromkeys([*resume.skills, *extract_skills(resume.text)]))
        return [self._score(resume, resume_skills, job, texts[i], emb[i], tfidf[i], method)
                for i, job in enumerate(jobs)]

    # ------------------------------------------------------------- components
    def _skills(self, resume_skills: list[str], job_skills: dict[str, str]):
        have = {s.lower(): s for s in resume_skills}
        # Add implied skills (PostgreSQL => SQL); remember which explicit skill implied them.
        frontier = list(resume_skills)
        while frontier:
            src = frontier.pop()
            for imp in IMPLIES.get(src, ()):
                if imp.lower() not in have:
                    have[imp.lower()] = src
                    frontier.append(imp)
        fam_index: dict[str, list[str]] = {}
        for s in resume_skills:
            f = skill_family(s)
            if f:
                fam_index.setdefault(f, []).append(s)
        items: list[SkillItem] = []
        earned = total = 0.0
        for skill, importance in job_skills.items():
            w = 1.0 if importance == "required" else 0.5
            total += w
            if skill.lower() in have:
                src = have[skill.lower()]
                items.append(SkillItem(skill, "matched", importance, None if src.lower() == skill.lower() else src))
                earned += w
                continue
            fam = skill_family(skill)
            related = [s for s in fam_index.get(fam, []) if s.lower() != skill.lower()] if fam else []
            if related:
                items.append(SkillItem(skill, "partial", importance, related[0]))
                earned += 0.5 * w
            else:
                items.append(SkillItem(skill, "missing", importance))
        score = 100.0 * earned / total if total else None
        return score, items

    def _experience(self, resume: ResumeProfile, job: JobProfile, job_text: str):
        lo, hi = (job.min_years, job.max_years) if job.min_years is not None else required_experience(job_text)
        months = resume.experience_months
        if months is None:
            yrs = explicit_years(resume.text)
            months = int(yrs * 12) if yrs is not None else 0
        cand_years = (months + 0.5 * resume.internship_months) / 12.0
        info = {"required_min_years": lo, "required_max_years": hi, "candidate_years": round(cand_years, 1)}
        if lo is None:
            return None, info, "The job does not state an experience requirement."
        if lo <= 0:
            return 100.0, info, "Entry-level role: no prior experience required."
        if cand_years >= lo:
            if hi is not None and cand_years > hi + 4:
                return 85.0, info, f"You have ~{cand_years:.1f} years, above the {lo:g}-{hi:g} year range (possibly over-qualified)."
            return 100.0, info, f"You have ~{cand_years:.1f} years of experience; the job asks for {lo:g}+."
        score = 100.0 * cand_years / lo
        return round(score, 1), info, f"You have ~{cand_years:.1f} years of experience; the job asks for {lo:g}+."

    def _education(self, resume: ResumeProfile, job_text: str):
        req_level, req_fields = required_education(job_text)
        edu_text = resume.degree_text or resume.text
        cand_level = highest_degree_level(edu_text) or highest_degree_level(resume.text)
        cand_fields = fields_in(edu_text)
        info = {"required_level": LEVEL_NAMES[req_level], "candidate_level": LEVEL_NAMES[cand_level],
                "required_fields": sorted(req_fields), "candidate_fields": sorted(cand_fields)}
        if req_level == 0 and not req_fields:
            return None, info, "The job does not state an education requirement."
        if cand_level == 0:
            return 40.0, info, "No degree could be detected on your resume."
        if req_level == 0 or cand_level >= req_level:
            score = 100.0
        elif cand_level == req_level - 1:
            score = 55.0
        else:
            score = 20.0
        note = f"Your highest detected qualification ({LEVEL_NAMES[cand_level]}) vs. required ({LEVEL_NAMES[req_level]})."
        if req_fields:
            if cand_fields & req_fields:
                note += " Field of study matches."
            elif any(RELATED_FIELDS.get(f, set()) & req_fields for f in cand_fields):
                score -= 10
                note += " Field of study is related but not an exact match."
            elif cand_fields:
                score -= 25
                note += f" Field of study differs (job mentions {', '.join(sorted(req_fields))})."
        return max(0.0, score), info, note

    # ------------------------------------------------------------- assemble
    def _score(self, resume, resume_skills, job, job_text, emb, tfidf, method) -> MatchOutput:
        tfidf_scaled = _scale(tfidf, TFIDF_LOW, TFIDF_HIGH)
        if emb is not None:
            semantic = 100 * (EMB_BLEND * _scale(emb, EMB_LOW, EMB_HIGH) + (1 - EMB_BLEND) * tfidf_scaled)
        else:
            semantic = 100 * tfidf_scaled

        job_skills = job.skills if job.skills is not None else extract_job_skills(job_text)
        skill_score, items = self._skills(resume_skills, job_skills)
        exp_score, exp_info, exp_note = self._experience(resume, job, job_text)
        edu_score, edu_info, edu_note = self._education(resume, job_text)

        comps = {"semantic": semantic, "skills": skill_score, "experience": exp_score, "education": edu_score}
        active = {k: self.weights[k] for k, v in comps.items() if v is not None and self.weights[k] > 0}
        tot = sum(active.values()) or 1.0
        eff = {k: round(100 * active.get(k, 0.0) / tot, 2) for k in comps}
        overall = sum(comps[k] * eff[k] / 100 for k in active)
        overall = round(float(np.clip(overall, 0, 100)), 1)

        matched = [i.skill for i in items if i.status == "matched"]
        partial = [{"skill": i.skill, "related": i.matched_with} for i in items if i.status == "partial"]
        missing = [i.skill for i in items if i.status == "missing"]
        missing_req = [i.skill for i in items if i.status == "missing" and i.importance == "required"]
        missing_pref = [i.skill for i in items if i.status == "missing" and i.importance == "preferred"]

        explanation = [
            f"Overall {overall:.0f}/100 = " + " + ".join(
                f"{k} {comps[k]:.0f}×{eff[k]:.0f}%" for k in comps if comps[k] is not None and eff[k] > 0),
            f"Text similarity: {semantic:.0f}/100 (method: {method}; TF-IDF cosine {tfidf:.2f}"
            + (f", embedding coverage {emb:.2f})" if emb is not None else ")"),
        ]
        if skill_score is not None:
            explanation.append(f"Skills: {len(matched)} matched, {len(partial)} partially matched, {len(missing)} missing "
                               f"of {len(items)} skills found in the job description ({skill_score:.0f}/100).")
        else:
            explanation.append("Skills: no recognised skills found in the job description; component excluded.")
        explanation.append(f"Experience: {exp_note}" + ("" if exp_score is not None else " Component excluded."))
        explanation.append(f"Education: {edu_note}" + ("" if edu_score is not None else " Component excluded."))

        strengths, improvements, suggestions = [], [], []
        if skill_score is not None and skill_score >= 70:
            strengths.append(f"Strong skill coverage: you have {len(matched)} of {len(items)} skills the job lists.")
        if matched:
            strengths.append("Relevant skills on your resume: " + ", ".join(matched[:8]) + ".")
        if semantic >= 60:
            strengths.append("Your resume's overall content closely reflects the language and responsibilities in the job description.")
        if exp_score is not None and exp_score >= 100:
            strengths.append(exp_note)
        if edu_score is not None and edu_score >= 90:
            strengths.append("Your education meets the stated requirement.")

        if missing_req:
            improvements.append("Missing required skills: " + ", ".join(missing_req[:10]) + ".")
            suggestions.append("If you have experience with " + ", ".join(missing_req[:5]) +
                               ", add it explicitly to your skills section and show it in a project or work bullet.")
            suggestions.append("Otherwise, consider a short project or course to build: " + ", ".join(missing_req[:3]) + ".")
        if missing_pref:
            improvements.append("Nice-to-have skills not found: " + ", ".join(missing_pref[:8]) + ".")
        for p in partial[:4]:
            suggestions.append(f"You list {p['related']}, which is related to {p['skill']}. Mention any {p['skill']} exposure "
                               f"or highlight transferable work with {p['related']}.")
        if semantic < 45:
            improvements.append("The wording of your resume differs substantially from the job description.")
            suggestions.append("Tailor your summary and bullet points to mirror the responsibilities in the job description "
                               "(use the same terminology where it truthfully applies).")
        if exp_score is not None and exp_score < 100:
            improvements.append(exp_note)
            suggestions.append("Quantify the scope and duration of your experience (dates, team size, impact) and include "
                               "relevant internships or substantial projects.")
        if edu_score is not None and edu_score < 90:
            improvements.append(edu_note)
            if edu_info["candidate_level"] == LEVEL_NAMES[0]:
                suggestions.append("Add a clearly labelled Education section with degree, institution and graduation year.")
        if not re.search(r"\d+\s*%|\d+x\b|\b\d{2,}\b", resume.text):
            suggestions.append("Add measurable outcomes (e.g. 'reduced latency by 30%') to make your impact concrete.")
        if not suggestions:
            suggestions.append("Your resume is well aligned. Keep the most relevant projects near the top and tailor the summary to this role.")
        if not strengths:
            strengths.append("No strong alignment signals were found for this particular job.")

        return MatchOutput(
            overall_score=overall,
            semantic_score=round(semantic, 1),
            embedding_similarity=round(emb, 4) if emb is not None else None,
            tfidf_similarity=round(tfidf, 4),
            skill_score=None if skill_score is None else round(skill_score, 1),
            experience_score=None if exp_score is None else round(exp_score, 1),
            education_score=None if edu_score is None else round(edu_score, 1),
            matched_skills=matched, partial_skills=partial, missing_skills=missing,
            skill_breakdown=items, strengths=strengths, improvements=improvements, suggestions=suggestions,
            explanation=explanation, weights=dict(self.weights), effective_weights=eff, method=method,
            details={"experience": exp_info, "education": edu_info},
        )
