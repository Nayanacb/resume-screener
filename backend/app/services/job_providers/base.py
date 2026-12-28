"""Pluggable job-data providers.

The app currently ships with ``LocalJsonProvider`` (the bundled demo dataset). To integrate a
legitimate job-data source in the future (e.g. an official API you have a licence for),
implement ``JobProvider.fetch()`` returning dicts in the same shape and register it in
``PROVIDERS``; ``scripts/seed_jobs.py --provider <name>`` will then import its postings.
Respect each provider's terms of service — do not scrape sites that forbid it.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]


class JobProvider(ABC):
    name: str

    @abstractmethod
    def fetch(self) -> list[dict]:
        """Return postings with keys: title, company, location, employment_type, experience_min,
        experience_max, experience_level, description, summary, apply_url, required_skills,
        preferred_skills, is_sample, source."""


class LocalJsonProvider(JobProvider):
    name = "sample"

    def __init__(self, path: Path | None = None):
        self.path = path or REPO_ROOT / "scripts" / "data" / "sample_jobs.json"

    def fetch(self) -> list[dict]:
        return json.loads(self.path.read_text(encoding="utf-8"))


PROVIDERS: dict[str, type[JobProvider]] = {"sample": LocalJsonProvider}
