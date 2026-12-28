# Developer Setup Guide

## Prerequisites
* Python 3.11+ (developed with 3.13; Docker image uses 3.12)
* Node.js 20+ (developed with 22) and npm
* PostgreSQL 14+ (developed with 16) — local install or `docker compose up db`

## 1. Database
```bash
# Option A: Docker
docker compose up -d db
# Option B: local PostgreSQL
sudo -u postgres psql -c "CREATE USER resume WITH PASSWORD 'resume' CREATEDB;"
sudo -u postgres psql -c "CREATE DATABASE resume_screener OWNER resume;"
sudo -u postgres psql -c "CREATE DATABASE resume_screener_test OWNER resume;"   # for pytest
```

## 2. Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install --index-url https://download.pytorch.org/whl/cpu torch   # optional: CPU-only torch (smaller)
pip install -r requirements.txt
cp .env.example .env            # then set JWT_SECRET_KEY (python -c "import secrets;print(secrets.token_urlsafe(48))")
alembic upgrade head
python ../scripts/seed.py       # sample jobs + demo accounts
uvicorn app.main:app --reload --port 8000
```
Swagger UI: http://localhost:8000/docs · ML status: http://localhost:8000/api/ml/status

The first start downloads the embedding model (~90 MB) from Hugging Face into `~/.cache`. Without
internet access the engine logs a warning and uses the TF-IDF fallback; `/api/ml/status` reports which.

## 3. Frontend
```bash
cd frontend
npm install
npm run dev          # http://localhost:5173 — /api is proxied to localhost:8000
```
For a separately hosted API set `VITE_API_URL` (see `frontend/.env.example`).

## 4. Tests
```bash
# backend (uses resume_screener_test; runs the Alembic migrations down/up)
cd backend && python -m pytest -q
# ML engine
cd .. && python -m pytest -q ml/tests
# frontend
cd frontend && npm test
# ML evaluation report
python -m ml.evaluation.evaluate            # add --no-embeddings to force TF-IDF
```
Override the test database with `DATABASE_URL=... python -m pytest`. Backend tests disable embeddings
for speed and determinism; set `TEST_EMBEDDINGS=true` to exercise the model path.

## 5. Useful scripts
| Script | Purpose |
|--------|---------|
| `scripts/seed.py` | Seed sample jobs and demo users (`--jobs-only`, `--jobs file.json`) |
| `scripts/generate_sample_jobs.py` | Regenerate `scripts/data/sample_jobs.json` and the TF-IDF background corpus |
| `scripts/make_sample_resumes.py` | Regenerate the fictional sample resumes in `docs/samples/` |
| `scripts/benchmark.py` | Latency / concurrency measurement against a running server |

## 6. Project layout
See the README "Architecture" section. Conventions:
* All business logic for user-owned data goes through ownership-checked helpers (`get_owned_resume`, …).
* Schema changes: edit `backend/app/models/__init__.py`, then `alembic revision --autogenerate -m "…"`.
* The ML package (`ml/`) has no dependency on the web app and can be imported on its own.

## 7. Adding a job-data provider
Implement `JobProvider.fetch()` in `backend/app/services/job_providers/` (return dicts shaped like
`scripts/data/sample_jobs.json`), register it in `PROVIDERS`, then run
`python ../scripts/seed.py --provider <name>` or `POST /api/admin/jobs/import/<name>`. Only use sources
whose terms permit it.

## 8. Real e-mail
Set `EMAIL_MODE=smtp` and the `SMTP_*` variables (any SMTP server, e.g. a Gmail app password or a free
transactional e-mail tier). In production, `DEV_EXPOSE_TOKENS` is ignored and tokens are never returned
by the API.
