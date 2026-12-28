"""Offline evaluation of the matching engine on the bundled author-labelled sanity-check set.

Usage (from the repo root):
    python -m ml.evaluation.evaluate            # hybrid engine (embeddings if available)
    python -m ml.evaluation.evaluate --json     # machine-readable output

Metrics
  * Ranking (per resume, over all 36 sample jobs, graded labels 0-3):
      NDCG@5, Precision@5 (relevant = label >= 2), MRR (first label-3 job), and
      pairwise accuracy (fraction of (label>0, label=0) pairs ordered correctly).
  * Skill extraction: micro precision / recall / F1 on annotated sentences.
Baselines: TF-IDF cosine alone, and skill-overlap alone, so the contribution of the hybrid
score can be compared.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from ..preprocessing.skills import extract_job_skills, extract_skills
from ..scoring.scorer import JobProfile, MatchEngine, ResumeProfile
from ..scoring.tfidf import tfidf_similarity_matrix

ROOT = Path(__file__).resolve().parents[2]
DATASET = Path(__file__).with_name("dataset.json")
JOBS = ROOT / "scripts" / "data" / "sample_jobs.json"


def ndcg_at_k(rels_in_rank_order: list[int], k: int) -> float:
    def dcg(r):
        return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(r[:k]))
    ideal = dcg(sorted(rels_in_rank_order, reverse=True))
    return dcg(rels_in_rank_order) / ideal if ideal else 0.0


def ranking_metrics(scores: list[float], labels: list[int]) -> dict:
    order = np.argsort(-np.asarray(scores), kind="stable")
    ranked = [labels[i] for i in order]
    mrr = next((1.0 / (i + 1) for i, g in enumerate(ranked) if g == 3), 0.0)
    pos = [s for s, l in zip(scores, labels) if l > 0]
    neg = [s for s, l in zip(scores, labels) if l == 0]
    pairs = [(p > n) + 0.5 * (p == n) for p in pos for n in neg]
    return {"ndcg@5": ndcg_at_k(ranked, 5), "p@5": sum(g >= 2 for g in ranked[:5]) / 5, "mrr": mrr,
            "pairwise_acc": float(np.mean(pairs)) if pairs else float("nan")}


def run(use_embeddings: bool = True) -> dict:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    jobs = json.loads(JOBS.read_text(encoding="utf-8"))
    engine = MatchEngine(use_embeddings=use_embeddings)
    job_profiles = [JobProfile(description=j["description"], title=j["title"],
                               skills={**{s: "preferred" for s in j["preferred_skills"]}, **{s: "required" for s in j["required_skills"]}},
                               min_years=j["experience_min"], max_years=j["experience_max"]) for j in jobs]
    systems = {"hybrid": [], "tfidf_only": [], "skills_only": []}
    method = None
    for r in data["resumes"]:
        labels = [r["labels"].get(j["title"], 0) for j in jobs]
        prof = ResumeProfile(text=r["text"], skills=extract_skills(r["text"]),
                             experience_months=r["experience_months"], internship_months=r["internship_months"])
        outs = engine.match_many(prof, job_profiles)
        method = outs[0].method
        systems["hybrid"].append(ranking_metrics([o.overall_score for o in outs], labels))
        tf = tfidf_similarity_matrix([r["text"]], [f"{j['title']}\n{j['description']}" for j in jobs])[0]
        systems["tfidf_only"].append(ranking_metrics(tf.tolist(), labels))
        systems["skills_only"].append(ranking_metrics([o.skill_score or 0 for o in outs], labels))
    summary = {name: {m: round(float(np.nanmean([x[m] for x in rows])), 3) for m in rows[0]} for name, rows in systems.items()}

    tp = fp = fn = 0
    for ex in data["skill_extraction"]:
        pred, gold = set(extract_skills(ex["text"])), set(ex["skills"])
        tp += len(pred & gold); fp += len(pred - gold); fn += len(gold - pred)
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    skill = {"precision": round(p, 3), "recall": round(rc, 3), "f1": round(2 * p * rc / (p + rc) if p + rc else 0, 3),
             "examples": len(data["skill_extraction"])}
    # JD skill-extraction check against the structured skill lists of the sample jobs
    jtp = jfp = jfn = 0
    for j in jobs:
        pred = set(extract_job_skills(j["description"]))
        gold = set(j["required_skills"]) | set(j["preferred_skills"])
        jtp += len(pred & gold); jfp += len(pred - gold); jfn += len(gold - pred)
    jd = {"precision": round(jtp / (jtp + jfp), 3), "recall": round(jtp / (jtp + jfn), 3), "jobs": len(jobs)}
    return {"method": method, "n_resumes": len(data["resumes"]), "n_jobs": len(jobs), "ranking": summary,
            "resume_skill_extraction": skill, "job_skill_extraction": jd}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-embeddings", action="store_true")
    args = ap.parse_args()
    res = run(use_embeddings=not args.no_embeddings)
    if args.json:
        print(json.dumps(res, indent=2))
        return
    print(f"Text-similarity method: {res['method']}  |  {res['n_resumes']} resumes x {res['n_jobs']} jobs")
    print(f"{'system':<14}{'NDCG@5':>9}{'P@5':>8}{'MRR':>8}{'PairAcc':>10}")
    for name, m in res["ranking"].items():
        print(f"{name:<14}{m['ndcg@5']:>9.3f}{m['p@5']:>8.3f}{m['mrr']:>8.3f}{m['pairwise_acc']:>10.3f}")
    print("Resume skill extraction:", res["resume_skill_extraction"])
    print("Job skill extraction:   ", res["job_skill_extraction"])


if __name__ == "__main__":
    main()
