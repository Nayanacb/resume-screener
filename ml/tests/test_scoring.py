import pytest

from ml.scoring.recommender import rank_jobs
from ml.scoring.scorer import JobProfile, MatchEngine, ResumeProfile, validate_weights
from ml.scoring.tfidf import tfidf_similarity, tfidf_similarity_matrix

RESUME = ResumeProfile(
    text="Backend engineer. Built REST APIs in Python with FastAPI and PostgreSQL, deployed with Docker on AWS. "
         "B.Tech in Computer Science, 2021.", skills=["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"],
    experience_months=36, degree_text="B.Tech Computer Science")
BACKEND_JD = JobProfile(description="Backend Engineer. Requirements: 2+ years of experience. Python, FastAPI, SQL, "
                                    "Docker, Kubernetes. Bachelor's degree in Computer Science.", title="Backend Engineer")
DESIGN_JD = JobProfile(description="UI/UX Designer. Requirements: Figma, user research, wireframes, prototyping, "
                                   "visual design portfolio. Degree in Design.", title="Designer")


@pytest.fixture(scope="module")
def engine():
    return MatchEngine(use_embeddings=False)


def test_tfidf_similarity_properties():
    a = "python developer building fastapi services with postgresql"
    assert tfidf_similarity(a, a) == pytest.approx(1.0, abs=1e-6)
    assert tfidf_similarity(a, "watercolour painting and pottery classes") < 0.05
    m = tfidf_similarity_matrix([a], [a, "java spring"])
    assert m.shape == (1, 2) and m[0, 0] > m[0, 1]
    assert tfidf_similarity("", a) == 0.0


def test_scores_within_bounds(engine):
    for jd in (BACKEND_JD, DESIGN_JD):
        out = engine.match(RESUME, jd)
        for v in (out.overall_score, out.semantic_score, out.skill_score, out.experience_score, out.education_score):
            assert v is None or 0 <= v <= 100


def test_relevant_job_scores_higher(engine):
    assert engine.match(RESUME, BACKEND_JD).overall_score > engine.match(RESUME, DESIGN_JD).overall_score + 25


def test_skill_classification_with_implication_and_partial(engine):
    jd = JobProfile(description="Need Python, SQL, MySQL, Kubernetes and Figma experience for this role please.")
    out = engine.match(RESUME, jd)
    status = {i.skill: (i.status, i.matched_with) for i in out.skill_breakdown}
    assert status["Python"] == ("matched", None)
    assert status["SQL"] == ("matched", "PostgreSQL")  # implied by PostgreSQL
    assert status["MySQL"][0] == "partial"  # same family as PostgreSQL
    assert status["Figma"] == ("missing", None)
    assert out.missing_skills and out.suggestions


def test_identical_profile_is_deterministic(engine):
    a = engine.match(RESUME, BACKEND_JD)
    b = engine.match(RESUME, BACKEND_JD)
    assert a.overall_score == b.overall_score


def test_weights_validation_and_redistribution(engine):
    with pytest.raises(ValueError):
        validate_weights({"semantic": 50, "skills": 50, "experience": 50, "education": 0})
    out = engine.match(RESUME, JobProfile(description="We build Python and Docker tools for internal teams every day."))
    assert out.experience_score is None and out.education_score is None
    assert out.effective_weights["experience"] == 0 and sum(out.effective_weights.values()) == pytest.approx(100, abs=0.05)


def test_experience_shortfall_lowers_score(engine):
    junior = ResumeProfile(text=RESUME.text, skills=RESUME.skills, experience_months=6, degree_text=RESUME.degree_text)
    jd = JobProfile(description="Senior engineer, 8+ years of experience with Python and FastAPI.")
    assert engine.match(junior, jd).experience_score < 20
    assert engine.match(RESUME, jd).experience_score == pytest.approx(37.5)


def test_empty_inputs_raise(engine):
    with pytest.raises(ValueError):
        engine.match(ResumeProfile(text=""), BACKEND_JD)
    with pytest.raises(ValueError):
        engine.match(RESUME, JobProfile(description=" "))


def test_ranking_correctness(engine):
    jobs = [("design", DESIGN_JD), ("backend", BACKEND_JD),
            ("data", JobProfile(description="Data analyst: SQL, Excel, Power BI dashboards, statistics."))]
    ranked = rank_jobs(engine, RESUME, jobs)
    assert ranked[0].job_id == "backend"
    scores = [r.result.overall_score for r in ranked]
    assert scores == sorted(scores, reverse=True)
    assert len(rank_jobs(engine, RESUME, jobs, top_k=2)) == 2
    assert rank_jobs(engine, RESUME, []) == []


def test_evaluation_runs():
    from ml.evaluation.evaluate import run
    res = run(use_embeddings=False)
    assert res["n_resumes"] == 10 and 0 <= res["ranking"]["hybrid"]["ndcg@5"] <= 1
    assert res["resume_skill_extraction"]["f1"] > 0.8
