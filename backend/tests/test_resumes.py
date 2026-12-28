from tests.conftest import SAMPLES, register_and_login, upload


def test_upload_pdf_and_parse(client, auth):
    r = upload(client, auth, "priya_verma_backend.pdf")
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["file_type"] == "pdf" and d["version"] == 1 and d["status"] == "parsed"
    p = d["parsed"]
    assert p["full_name"] == "Priya Verma"
    assert p["email"] == "priya.verma@example.com"
    assert p["phone"]
    assert p["highest_degree"] == "B.Tech"
    assert any("Technology Patna" in (e["institution"] or "") for e in p["education"])
    assert p["total_experience_months"] > 12 and p["internship_months"] == 3
    names = {s["name"] for s in d["skills"]}
    assert {"Python", "FastAPI", "PostgreSQL", "Docker", "Go"} <= names
    assert p["certifications"] and p["achievements"] and len(p["projects"]) == 2
    assert "stored_filename" not in r.text and "storage" not in r.text  # no internal paths leaked


def test_upload_docx(client, auth):
    r = upload(client, auth, "rahul_kumar_ml.docx")
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["file_type"] == "docx"
    names = {s["name"] for s in d["skills"]}
    assert {"PyTorch", "scikit-learn", "Machine Learning"} <= names
    assert d["parsed"]["internships"]


def test_invalid_files(client, auth):
    def post(name, content, mime="application/pdf"):
        return client.post("/api/resumes/upload", headers=auth, files={"file": (name, content, mime)})
    assert post("cv.txt", b"hello world", "text/plain").status_code == 422
    assert post("cv.pdf", b"").status_code == 422
    r = post("fake.pdf", b"this is not really a pdf file at all")
    assert r.status_code == 422 and "not a valid PDF" in r.json()["detail"]
    assert post("fake.docx", b"PK\x03\x04garbage").status_code == 422
    r = post("image_only.pdf", (SAMPLES / "image_only.pdf").read_bytes())
    assert r.status_code == 422 and "scanned" in r.json()["detail"].lower()


def test_file_size_limit(client, auth, monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "MAX_UPLOAD_MB", 0)
    r = upload(client, auth, "priya_verma_backend.pdf")
    assert r.status_code == 413


def test_versioning_edit_and_delete(client, auth):
    first = upload(client, auth, "priya_verma_backend.pdf").json()
    second = upload(client, auth, "priya_verma_backend.docx", replaces_id=str(first["id"])).json()
    assert second["lineage_id"] == first["lineage_id"] and second["version"] == 2
    assert len(client.get("/api/resumes", headers=auth).json()) == 2  # old version preserved

    r = client.put(f"/api/resumes/{second['id']}", headers=auth,
                   json={"full_name": "Priya V.", "skills": ["python", "Kubernetes", "postgres", "Some Niche Tool"],
                         "education": [{"degree": "M.Tech", "institution": "IIT Delhi", "year": 2025, "level": 3}]})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["parsed"]["full_name"] == "Priya V." and d["parsed"]["is_edited"] is True
    assert d["parsed"]["highest_degree"] == "M.Tech"
    assert [s["name"] for s in d["skills"]] == ["Python", "Kubernetes", "PostgreSQL", "Some Niche Tool"]

    f = client.get(f"/api/resumes/{first['id']}/file", headers=auth)
    assert f.status_code == 200 and f.content.startswith(b"%PDF")
    assert client.delete(f"/api/resumes/{first['id']}", headers=auth).status_code == 200
    assert client.get(f"/api/resumes/{first['id']}", headers=auth).status_code == 404


def test_users_cannot_access_each_others_resumes(client, auth):
    rid = upload(client, auth).json()["id"]
    other = register_and_login(client, email="eve@example.com")
    assert client.get(f"/api/resumes/{rid}", headers=other).status_code == 404
    assert client.get(f"/api/resumes/{rid}/file", headers=other).status_code == 404
    assert client.put(f"/api/resumes/{rid}", headers=other, json={"full_name": "hacked"}).status_code == 404
    assert client.delete(f"/api/resumes/{rid}", headers=other).status_code == 404
    assert client.get("/api/resumes", headers=other).json() == []
    # cannot create a "new version" of someone else's resume
    assert upload(client, other, replaces_id=str(rid)).status_code == 404
    assert client.get(f"/api/resumes/{rid}", headers=auth).json()["parsed"]["full_name"] == "Priya Verma"
