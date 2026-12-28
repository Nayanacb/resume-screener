from tests.conftest import register_and_login, upload

JD = """We are hiring a Backend Engineer.
Requirements:
- 2+ years of experience building backend services.
- Bachelor's degree in Computer Science or related field.
- Strong Python, FastAPI and PostgreSQL skills; experience with Docker and REST APIs.
- Experience with Kubernetes.
Nice to have:
- Kafka, GraphQL
"""


def test_analyze_produces_real_explainable_scores(client, auth):
    rid = upload(client, auth).json()["id"]
    r = client.post("/api/matching/analyze", headers=auth,
                    json={"resume_id": rid, "job_description": JD, "job_title": "Backend Engineer", "company": "Acme"})
    assert r.status_code == 201, r.text
    d = r.json()
    assert 0 <= d["overall_score"] <= 100
    assert {"Python", "FastAPI", "PostgreSQL", "Docker", "REST API"} <= set(d["matched_skills"])
    assert "Kubernetes" in d["missing_skills"]
    assert {b["skill"]: b["importance"] for b in d["skill_breakdown"]}["Apache Kafka"] == "preferred"
    assert d["experience_score"] == 100 and d["education_score"] == 100
    assert d["strengths"] and d["suggestions"] and d["explanation"]
    assert abs(sum(d["weights"].values()) - 100) < 1e-6
    # persisted & retrievable
    assert client.get(f"/api/matching/{d['id']}", headers=auth).json()["overall_score"] == d["overall_score"]
    hist = client.get("/api/matching/history", headers=auth).json()
    assert hist["total"] == 1 and hist["items"][0]["job_title"] == "Backend Engineer"


def test_related_job_scores_higher_than_unrelated(client, auth):
    rid = upload(client, auth).json()["id"]
    unrelated = ("Digital Marketing Associate. Requirements: SEO, social media marketing campaigns, Excel reporting, "
                 "copywriting and brand communication. Bachelor's degree in Marketing.")
    a = client.post("/api/matching/analyze", headers=auth, json={"resume_id": rid, "job_description": JD}).json()
    b = client.post("/api/matching/analyze", headers=auth, json={"resume_id": rid, "job_description": unrelated}).json()
    assert a["overall_score"] > b["overall_score"] + 20


def test_analyze_validation_and_ownership(client, auth):
    rid = upload(client, auth).json()["id"]
    assert client.post("/api/matching/analyze", headers=auth, json={"resume_id": rid, "job_description": "too short"}).status_code == 422
    other = register_and_login(client, email="mallory@example.com")
    assert client.post("/api/matching/analyze", headers=other, json={"resume_id": rid, "job_description": JD}).status_code == 404
    mid = client.post("/api/matching/analyze", headers=auth, json={"resume_id": rid, "job_description": JD}).json()["id"]
    assert client.get(f"/api/matching/{mid}", headers=other).status_code == 404
    assert client.get("/api/matching/history", headers=other).json()["total"] == 0


def test_recommendations_ranked_and_filtered(client, auth, seeded_jobs):
    upload(client, auth)
    r = client.get("/api/jobs/recommended", headers=auth, params={"limit": 50})
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == len(seeded_jobs)
    scores = [i["match_score"] for i in items]
    assert scores == sorted(scores, reverse=True)
    top5 = [i["title"] for i in items[:5]]
    assert any("Backend" in t or "Python" in t for t in top5), top5
    assert items[0]["is_sample"] is True

    f = client.get("/api/jobs/recommended", headers=auth, params={"employment_type": "Internship"}).json()["items"]
    assert f and all(i["employment_type"] == "Internship" for i in f)
    f = client.get("/api/jobs/recommended", headers=auth, params={"location": "patna"}).json()["items"]
    assert f and all("Patna" in i["location"] for i in f)
    f = client.get("/api/jobs/recommended", headers=auth, params={"min_score": 50}).json()["items"]
    assert all(i["match_score"] >= 50 for i in f)
    f = client.get("/api/jobs/recommended", headers=auth, params={"skill": "Kotlin"}).json()["items"]
    assert f and all("Kotlin" in i["required_skills"] + i["preferred_skills"] for i in f)


def test_recommendations_without_resume_is_empty(client, auth, seeded_jobs):
    r = client.get("/api/jobs/recommended", headers=auth).json()
    assert r["items"] == [] and r["resume_id"] is None


def test_jobs_list_detail_and_bookmarks(client, auth, seeded_jobs):
    lst = client.get("/api/jobs", headers=auth, params={"q": "Engineer", "page_size": 5}).json()
    assert lst["total"] > 5 and len(lst["items"]) == 5
    jid = lst["items"][0]["id"]
    detail = client.get(f"/api/jobs/{jid}", headers=auth).json()
    assert detail["description"] and detail["required_skills"]
    assert client.post(f"/api/jobs/{jid}/bookmark", headers=auth).status_code == 201
    assert client.post(f"/api/jobs/{jid}/bookmark", headers=auth).status_code == 201  # idempotent
    bms = client.get("/api/jobs/bookmarks", headers=auth).json()
    assert [b["id"] for b in bms] == [jid] and bms[0]["is_bookmarked"]
    assert client.get(f"/api/jobs/{jid}", headers=auth).json()["is_bookmarked"] is True
    other = register_and_login(client, email="other@example.com")
    assert client.get("/api/jobs/bookmarks", headers=other).json() == []
    assert client.delete(f"/api/jobs/{jid}/bookmark", headers=other).status_code == 404
    assert client.delete(f"/api/jobs/{jid}/bookmark", headers=auth).status_code == 200
    assert client.get("/api/jobs/bookmarks", headers=auth).json() == []
    assert client.post("/api/jobs/999999/bookmark", headers=auth).status_code == 404


def test_analyze_against_stored_job(client, auth, seeded_jobs):
    rid = upload(client, auth).json()["id"]
    jid = client.get("/api/jobs", headers=auth, params={"q": "Backend Engineer (Python)"}).json()["items"][0]["id"]
    d = client.post("/api/matching/analyze", headers=auth, json={"resume_id": rid, "job_id": jid}).json()
    assert d["job_posting_id"] == jid and d["job_title"] == "Backend Engineer (Python)"
    assert client.get(f"/api/jobs/{jid}", headers=auth).json()["match_score"] == d["overall_score"]


def test_dashboard_and_history(client, auth):
    empty = client.get("/api/dashboard/summary", headers=auth).json()
    assert empty["total_resumes"] == 0 and empty["average_score"] is None
    r1 = upload(client, auth).json()["id"]
    r2 = upload(client, auth, "priya_verma_backend.docx", replaces_id=str(r1)).json()["id"]
    for rid in (r1, r2):
        client.post("/api/matching/analyze", headers=auth, json={"resume_id": rid, "job_description": JD})
    s = client.get("/api/dashboard/summary", headers=auth).json()
    assert s["total_resumes"] == 2 and s["total_matches"] == 2 and s["average_score"] is not None
    a = client.get("/api/dashboard/activity", headers=auth).json()
    assert len(a["score_trend"]) == 2 and len(a["recent_matches"]) == 2
    lineages = client.get("/api/history/resumes", headers=auth).json()
    assert len(lineages) == 1 and [v["version"] for v in lineages[0]["versions"]] == [1, 2]
    cmp = client.get("/api/history/compare", headers=auth, params={"a": r1, "b": r2}).json()
    assert len(cmp["common_jobs"]) == 1


def test_admin_endpoints_require_admin(client, auth, db):
    from app.models import User
    job = {"title": "Platform Engineer", "company": "Example Co", "location": "Remote", "employment_type": "Full-time",
           "description": "We need a platform engineer with 3+ years of experience in Go, Kubernetes and Terraform. Nice to have: AWS."}
    assert client.post("/api/admin/jobs", headers=auth, json=job).status_code == 403
    u = db.query(User).filter_by(email="user@example.com").one()
    u.is_admin = True
    db.commit()
    r = client.post("/api/admin/jobs", headers=auth, json=job)
    assert r.status_code == 201, r.text
    d = r.json()
    assert {"Go", "Kubernetes", "Terraform"} <= set(d["required_skills"]) and "AWS" in d["preferred_skills"]
    assert client.delete(f"/api/admin/jobs/{d['id']}", headers=auth).status_code == 200
