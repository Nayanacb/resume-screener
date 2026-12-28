import os
import tempfile
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://resume:resume@localhost:5432/resume_screener_test")
os.environ["ENVIRONMENT"] = "test"
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["EMBEDDINGS_ENABLED"] = os.environ.get("TEST_EMBEDDINGS", "false")  # fast, deterministic tests
os.environ["EMAIL_MODE"] = "console"
os.environ["DEV_EXPOSE_TOKENS"] = "true"
os.environ["REQUIRE_EMAIL_VERIFICATION"] = "true"
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="rs-uploads-")
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-0123456789"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.database.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]
SAMPLES = BACKEND.parent / "docs" / "samples"


@pytest.fixture(scope="session", autouse=True)
def migrated_db():
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")  # exercises the real migrations
    yield


@pytest.fixture(autouse=True)
def clean_tables():
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE users, job_postings, revoked_tokens RESTART IDENTITY CASCADE"))


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


def register_and_login(client, email="user@example.com", password="Passw0rd!", name="Test User"):
    r = client.post("/api/auth/register", json={"full_name": name, "email": email, "password": password,
                                                 "confirm_password": password})
    assert r.status_code == 201, r.text
    token = r.json()["dev_token"]
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 200
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def auth(client):
    return register_and_login(client)


@pytest.fixture
def seeded_jobs(db):
    import json
    from app.services.job_service import seed_jobs
    jobs = json.loads((BACKEND.parent / "scripts" / "data" / "sample_jobs.json").read_text())
    seed_jobs(db, jobs)
    return jobs


def upload(client, headers, name="priya_verma_backend.pdf", **form):
    content = (SAMPLES / name).read_bytes()
    mime = "application/pdf" if name.endswith(".pdf") else \
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return client.post("/api/resumes/upload", headers=headers, files={"file": (name, content, mime)}, data=form)
