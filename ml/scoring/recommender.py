"""Rank job postings for a resume profile using the same hybrid MatchEngine."""
from __future__ import annotations

from dataclasses import dataclass

from .scorer import JobProfile, MatchEngine, MatchOutput, ResumeProfile


@dataclass
class Ranked:
    job_id: object
    result: MatchOutput


def rank_jobs(engine: MatchEngine, resume: ResumeProfile, jobs: list[tuple[object, JobProfile]],
              top_k: int | None = None) -> list[Ranked]:
    """Score every job and return them sorted by descending overall score (ties: skill score)."""
    if not jobs:
        return []
    outputs = engine.match_many(resume, [j for _, j in jobs])
    ranked = [Ranked(jid, out) for (jid, _), out in zip(jobs, outputs)]
    ranked.sort(key=lambda r: (r.result.overall_score, r.result.skill_score or 0.0), reverse=True)
    return ranked[:top_k] if top_k else ranked
