# MatchPoint — Resume Screener & Job-Match Recommender

A full-stack web application that parses resumes, scores how well a resume matches a job description,
shows skill gaps, suggests improvements and ranks jobs. The score is a weighted formula you can inspect.
Student project, NIT Patna.

React + TypeScript + Tailwind · FastAPI · PostgreSQL · scikit-learn · sentence-transformers.
No paid APIs are required.

---

## 1. Features

| Area | What works |
|------|------------|
| Accounts | Registration with validation, e-mail verification, login (JWT), logout (token revocation), forgot/reset password, profile editing, password change, account deletion |
| Resumes | Drag-and-drop PDF/DOCX upload (5 MB), magic-byte validation, scanned-PDF detection, structured parsing (name, e-mail, phone, links, education/degree/institution/year/score, work experience, internships, projects, certifications, achievements, skills by category), PDF preview, manual editing of every field, version history (re-upload keeps old versions), delete |
| Matching | Paste a JD or pick a stored job → overall score, semantic/skill/experience/education scores, matched / partially matched / missing skills (required vs nice-to-have), strengths, improvements, suggestions, "Why this score?" arithmetic |
| Recommendations | Every job scored and ranked against your resume; filters (role, location, experience level, employment type, skill, minimum match); sort by relevance / match / recent; bookmarks persisted in PostgreSQL |
| Dashboard | Totals, average & best score, saved jobs, score trend chart by resume version, recent analyses & uploads, top recommendations, quick actions |
| History | All analyses, resume lineages, version comparison (skills added/removed, score deltas on identical JDs) |
| Admin | Job catalogue CRUD, sample-dataset import, stats (admin users only) |

## 2. Technology stack

* **Frontend**: React 18, Vite 5, TypeScript, Tailwind CSS, React Router 6, Axios, Recharts, Lucide icons
* **Backend**: FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PyJWT, Argon2 (argon2-cffi)
* **Database**: PostgreSQL (JSONB for structured resume sections)
* **ML / NLP**: scikit-learn (TF-IDF, cosine), sentence-transformers (`all-MiniLM-L6-v2`), NumPy, Pandas
* **Parsing**: PyMuPDF (pdfplumber fallback), python-docx
* **Testing**: pytest + FastAPI TestClient, Vitest + React Testing Library

Resume parsing is rule- and dictionary-based; no NER model is used.

## 3. Architecture

Modular monolith with a separately packaged ML engine:

```
resume-screener/
├── frontend/                 React SPA
│   └── src/{components,pages,layouts,hooks,services,context,types,utils,__tests__}
├── backend/
│   ├── app/
│   │   ├── api/routes/       auth, users, resumes, matching, jobs, dashboard, history, admin
│   │   ├── core/             config (env), security (Argon2, JWT), rate limiting
│   │   ├── models/           SQLAlchemy models
│   │   ├── schemas/          Pydantic request/response models
│   │   ├── services/         parsing/, resume, job, email, ml_engine glue, job_providers/
│   │   ├── database/         engine & session
│   │   ├── ml/               adapter that exposes the top-level ml package
│   │   └── main.py           FastAPI app, CORS, error handlers, security headers
│   ├── migrations/           Alembic
│   ├── storage/uploads/      private file storage (git-ignored, never served statically)
│   └── tests/                pytest suite
├── ml/                       Standalone ML engine (no web dependencies)
│   ├── preprocessing/        text cleaning, skill taxonomy & extraction, experience/education signals
│   ├── embeddings/           sentence-transformer encoder with graceful fallback
│   ├── scoring/              TF-IDF, hybrid scorer, recommender
│   ├── evaluation/           labelled sanity-check set + metrics script
│   ├── data/                 TF-IDF background corpus
│   └── tests/
├── scripts/                  seed, sample data generators, benchmark
├── docs/                     API, database, ML methodology, developer setup, user manual, sample resumes
├── docker-compose.yml, render.yaml, .env.example
```

Request flow: React → Axios (JWT header) → FastAPI router → ownership-checked service → SQLAlchemy /
ML engine → Pydantic response. Uploaded files are stored under random UUID names outside any public
directory and are only reachable through the authenticated `/api/resumes/{id}/file` endpoint.

## 4. Database schema (overview)

`users`, `user_profiles`, `resumes` (versioned via `lineage_id` + `version`), `parsed_resume_data`
(JSONB sections + immutable `original_extraction`), `resume_skills`, `job_postings`, `job_skills`,
`match_results`, `match_skill_breakdown`, `bookmarks`, `email_verification_tokens`,
`password_reset_tokens` (SHA-256 hashed tokens), `revoked_tokens`. Foreign keys with cascades, unique
constraints (e.g. one bookmark per user/job) and indexes on lookup columns. Full details:
**[docs/DATABASE.md](docs/DATABASE.md)**.

## 5. ML methodology (summary)

```
overall = 0.35·semantic + 0.40·skills + 0.15·experience + 0.10·education   (configurable, sum = 100)
semantic = 0.65·embedding coverage + 0.35·TF-IDF cosine   (TF-IDF only if the model is unavailable)
skills   = coverage of JD skills; required ×1, nice-to-have ×0.5; related skill = half credit
```
Skills are normalised with a ~190-entry dictionary of synonyms (JS→JavaScript, Postgres→PostgreSQL,
ML→Machine Learning), with context rules that prevent false matches (Java ≠ JavaScript, "go to" ≠ Go).
Components the JD doesn't specify are excluded and their weight redistributed. Every result explains
its arithmetic. The score is **not** a hiring probability.

Evaluation on a small, synthetic, author-labelled set (10 resumes × 36 sample jobs), TF-IDF mode:
NDCG@5 0.941, MRR 1.000, pairwise accuracy 0.955; skill extraction F1 0.967. On this set the hybrid
did not rank better than TF-IDF alone
(NDCG@5 0.941 vs 0.950). What it adds is a score breakdown you can read. Full details, calibration and
limitations: **[docs/ML_METHODOLOGY.md](docs/ML_METHODOLOGY.md)**.

## 6. Installation

Prerequisites: Python 3.11+, Node 20+, PostgreSQL 14+ (or Docker). Detailed walkthrough:
**[docs/DEVELOPER_SETUP.md](docs/DEVELOPER_SETUP.md)**.

```bash
git clone <your-repo-url> resume-screener && cd resume-screener
```

## 7. Environment setup

| File | Purpose |
|------|---------|
| `backend/.env.example` → `backend/.env` | Backend settings (database, JWT secret, CORS, e-mail mode, ML weights) |
| `frontend/.env.example` → `frontend/.env` | `VITE_API_URL` (leave empty for local dev; Vite proxies `/api`) |
| `.env.example` → `.env` | docker-compose variables |

Key backend variables:

| Variable | Default | Meaning |
|----------|---------|---------|
| `DATABASE_URL` | `postgresql+psycopg://resume:resume@localhost:5432/resume_screener` | `postgres://` URLs are accepted too |
| `JWT_SECRET_KEY` | — (**must set**) | Long random secret; app refuses to start in production without it |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 1440 | Token lifetime |
| `CORS_ORIGINS`, `FRONTEND_URL` | localhost:5173 | Allowed origins / link base for e-mails |
| `MAX_UPLOAD_MB` | 5 | Upload limit |
| `EMAIL_MODE` | `console` | `console` (dev, nothing sent) or `smtp` (+ `SMTP_*`) |
| `DEV_EXPOSE_TOKENS` | true | In console mode outside production, return verification/reset links to the UI, clearly labelled |
| `REQUIRE_EMAIL_VERIFICATION` | true | Block login until verified |
| `RATE_LIMIT_ENABLED`, `AUTH_RATE_LIMIT`, `AUTH_RATE_WINDOW_SECONDS` | true, 10, 60 | Per-IP limit on auth endpoints |
| `EMBEDDINGS_ENABLED`, `EMBEDDING_MODEL` | true, `sentence-transformers/all-MiniLM-L6-v2` | Semantic model |
| `MATCH_WEIGHTS` | `semantic=35,skills=40,experience=15,education=10` | Must sum to 100 |

**Development e-mail verification mode.** With `EMAIL_MODE=console` no e-mail is sent. The API responds
with `email_sent: false, dev_mode: true` plus a one-time link, and the UI shows *"Development mode — no
e-mail was sent"* with that link. The link is also logged to the server console. In production this is
disabled automatically. Configure SMTP for real delivery.

## 8. Running the database

```bash
docker compose up -d db                     # or use a local PostgreSQL (see developer guide)
```

## 9. Running the backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install --index-url https://download.pytorch.org/whl/cpu torch     # optional, smaller CPU build
pip install -r requirements.txt
cp .env.example .env    # set JWT_SECRET_KEY
alembic upgrade head
python ../scripts/seed.py
uvicorn app.main:app --reload --port 8000     # Swagger: http://localhost:8000/docs
```

## 10. Running the frontend

```bash
cd frontend
npm install
npm run dev            # http://localhost:5173
```

Or run everything with Docker: `cp .env.example .env && docker compose up --build` → http://localhost:8080.

## 11. Migrations

```bash
cd backend
alembic upgrade head                               # apply
alembic downgrade -1                               # roll back one
alembic revision --autogenerate -m "message"       # after model changes
```

## 12. Tests

```bash
cd backend && python -m pytest -q          # 25 tests — auth, uploads, parsing, matching, jobs, bookmarks, access control
cd .. && python -m pytest -q ml/tests      # 20 tests — preprocessing, skills, similarity, bounds, ranking, empty input
cd frontend && npm test                    # 18 tests — auth forms, upload, matching flow, filters, dashboard
python -m ml.evaluation.evaluate           # ML evaluation report
```
Backend tests need the `resume_screener_test` database (or set `DATABASE_URL`).

## 13. Sample credentials (local demo only, created by `scripts/seed.py`)

| Role | E-mail | Password |
|------|--------|----------|
| User | `demo@example.com` | `DemoPass123` |
| Admin | `admin@example.com` | `AdminPass123` |

Fictional sample resumes for trying the app are in `docs/samples/` (PDF and DOCX).
The 36 seeded jobs use **fictional companies** and are labelled "Sample listing" in the UI; they are
not live vacancies and have no external apply links.

## 14. Deployment

**Render** (configuration included, deployment not yet verified): `render.yaml` defines a PostgreSQL database, the API (Docker) and the static
frontend:
1. Push the repository to GitHub, then *New → Blueprint* in Render and select it.
2. Set `CORS_ORIGINS`/`FRONTEND_URL` on the API to the frontend URL and `VITE_API_URL` on the frontend
   to the API URL; redeploy the frontend.
3. The API container runs `alembic upgrade head` on start. Seed jobs once from a Render shell:
   `python ../scripts/seed.py --jobs-only` (demo users are never created in production).
4. Free instances have 512 MB RAM, which is too little for PyTorch, so the blueprint sets
   `EMBEDDINGS_ENABLED=false` (TF-IDF fallback). Use a larger instance to enable embeddings.
5. For e-mail verification in production configure `EMAIL_MODE=smtp` and `SMTP_*`, then set
   `REQUIRE_EMAIL_VERIFICATION=true`.

For Railway, the intended setup is: deploy `backend/Dockerfile` with the repo root as build context, add a
PostgreSQL plugin (`postgres://` URLs are accepted), and deploy `frontend/` as a static site.

Uploaded files live on the container disk; on hosts with ephemeral disks attach a persistent volume to
`backend/storage/uploads` (or set `UPLOAD_DIR`).

## 15. Security

Argon2id password hashing · JWT with expiry, `jti` revocation on logout and `token_version`
invalidation on password change/reset · server-side Pydantic validation · file type checks by magic
bytes, size limit, DOCX decompression-size check · random server-side filenames, private storage,
authenticated downloads · per-user ownership checks on every resource (404 for others' IDs) · ORM-only
queries · CORS allow-list · rate limiting on auth endpoints · hashed one-time tokens · no
account enumeration on reset/resend · security headers · generic 500 responses (details only in logs) ·
`.env` files git-ignored, `.env.example` placeholders only.

The JWT is kept in `localStorage` for simplicity; this is exposed to XSS if any were introduced. An
httpOnly-cookie session would be a stronger choice for a production deployment.

## 16. Known limitations

* **Embeddings not yet evaluated**: all reported results use TF-IDF mode. The `all-MiniLM-L6-v2` path is
  implemented but has not been tested or calibrated on the evaluation set.
* **No OCR**: scanned/image-only PDFs are rejected with a message asking for a text-based file.
* **Rule-based parsing**: no NER model; unusual layouts (multi-column PDFs, graphics-heavy templates,
  non-English resumes) may parse imperfectly — users can correct everything manually.
* **Skill dictionary coverage**: ~190 canonical skills; others must be added manually.
* **Evaluation**: small, synthetic, author-labelled dataset; not a benchmark.
* **Jobs**: demo data only; no live job feed is integrated (a provider interface is in place).
* **Rate limiter and recommendation cache are in-process** (fine for one instance; use Redis for several).
* E-mail delivery requires an SMTP account; without it the app runs in clearly labelled development mode.
