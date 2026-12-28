# API Reference

Interactive documentation (Swagger UI) is served by the backend at **`/docs`**, and ReDoc at `/redoc`.
The OpenAPI schema is at `/openapi.json`.

* Base path: `/api`
* Auth: `Authorization: Bearer <JWT>` (obtained from `POST /api/auth/login`)
* Errors: `{"detail": "<human readable message>"}`; validation errors (422) also include
  `"errors": [{"field": "...", "message": "..."}]`.
* Status codes: 200/201 success · 400 bad token/password · 401 not authenticated · 403 forbidden /
  unverified · 404 not found (also used for resources owned by other users) · 409 conflict ·
  413 file too large · 422 validation / unparseable file · 429 rate-limited.

## Authentication — `/api/auth`

| Method | Path | Body | Notes |
|--------|------|------|-------|
| POST | `/register` | `{full_name, email, password, confirm_password}` | 201 → `AuthFlowOut`. Password ≥ 8 chars with a letter and a digit. Rate-limited. |
| POST | `/login` | `{email, password}` | → `{access_token, token_type, expires_at, user}`. 403 if e-mail not verified. Rate-limited. |
| POST | `/logout` | — | Revokes the current token's `jti`. |
| POST | `/verify-email` | `{token}` | Single-use, 24 h. |
| POST | `/resend-verification` | `{email}` | Generic response (no account enumeration). |
| POST | `/forgot-password` | `{email}` | Generic response; token valid 1 h. |
| POST | `/reset-password` | `{token, password, confirm_password}` | Invalidates all existing sessions. |
| GET | `/me` | — | Current user. |

`AuthFlowOut = {message, email_sent, dev_mode, dev_token, dev_link}`. `email_sent` is `true` only when
an SMTP server accepted the message. In development console mode (`EMAIL_MODE=console`,
`DEV_EXPOSE_TOKENS=true`, non-production) `dev_mode=true` and the token/link are returned so the flow
can be tested without e-mail; this never happens when `ENVIRONMENT=production`.

## Users — `/api/users`

| Method | Path | Body |
|--------|------|------|
| GET | `/me` | — |
| PUT | `/me` | any of `{full_name, headline, phone, location, bio, desired_role, linkedin_url, github_url}` |
| POST | `/me/change-password` | `{current_password, new_password, confirm_password}` (signs out all sessions) |
| DELETE | `/me` | `{password}` — deletes account, files and all data |

## Resumes — `/api/resumes`

| Method | Path | Notes |
|--------|------|-------|
| POST | `/upload` | `multipart/form-data`: `file` (PDF/DOCX, ≤ `MAX_UPLOAD_MB`), optional `title`, optional `replaces_id` (create a new version of an existing resume). Validates magic bytes; rejects empty, corrupt, password-protected and image-only PDFs with a clear 422 message. → `ResumeDetailOut` (includes `warnings`). |
| GET | `` | List with `skill_count`, `match_count`, `best_score`. |
| GET | `/{id}` | Parsed data, skills, warnings, text preview. |
| GET | `/{id}/file` | Authenticated file download (inline) for preview. |
| PUT | `/{id}` | Edit any of `title, full_name, email, phone, summary, education[], experience[], internships[], projects[], certifications[], achievements[], skills[]`. Skills are normalised (synonyms → canonical). Marks the record `is_edited`. |
| DELETE | `/{id}` | Deletes this version, its file and its analyses. |

## Matching — `/api/matching`

| Method | Path | Notes |
|--------|------|-------|
| POST | `/analyze` | `{resume_id, job_description (≥15 words), job_title?, company?}` **or** `{resume_id, job_id}` → `MatchDetailOut` (201, persisted). |
| GET | `/history?resume_id=&limit=&offset=` | `{items: MatchSummaryOut[], total}` |
| GET | `/{id}` | Full analysis. |
| DELETE | `/{id}` | Delete an analysis. |

`MatchDetailOut` fields: `overall_score, semantic_score, skill_score, experience_score, education_score`
(`null` = not applicable), `embedding_similarity, tfidf_similarity, method, matched_skills,
partial_skills[{skill, related}], missing_skills, skill_breakdown[{skill, status, importance,
matched_with}], strengths, improvements, suggestions, explanation, weights, effective_weights,
details{experience, education}, job_description, duration_ms, created_at`.

## Jobs — `/api/jobs`

| Method | Path | Notes |
|--------|------|-------|
| GET | `` | Catalogue. Query: `q` (title/company), `location`, `employment_type`, `experience_level`, `skill`, `max_experience`, `page`, `page_size`. |
| GET | `/filters` | Distinct locations, employment types and experience levels. |
| GET | `/recommended` | Ranked for `resume_id` (default: latest resume). Same filters plus `min_score` (0–100), `sort` = `relevance` \| `match` \| `recent`, `limit`. → `{resume_id, resume_title, method, items[], total}` with `match_score, skill_score, matched_skills, missing_skills` per job. |
| GET | `/bookmarks` | Saved jobs. |
| GET | `/{id}` | Job details incl. description, bookmark state and the user's last match score for it. |
| POST | `/{id}/bookmark` | Idempotent. |
| DELETE | `/{id}/bookmark` | 404 if not bookmarked by this user. |

## Dashboard — `/api/dashboard`

* `GET /summary` → `{full_name, total_resumes, total_matches, average_score, best_score, saved_jobs, latest_resume}`
* `GET /activity` → `{recent_resumes[], recent_matches[], score_trend[{resume_id, label, average_score, best_score, matches}]}`

## History — `/api/history`

* `GET /resumes` → resume lineages with all versions.
* `GET /compare?a=<resume_id>&b=<resume_id>` → skill differences, per-version stats, and score deltas
  for job descriptions analysed with both versions.

## Admin — `/api/admin` (requires `is_admin`)

`GET /stats`, `GET /jobs`, `POST /jobs`, `PUT /jobs/{id}`, `DELETE /jobs/{id}`,
`POST /jobs/import/{provider}` (currently `sample`). If `required_skills`/`preferred_skills` are omitted
when creating a job, they are extracted from the description.

## Meta

* `GET /api/health` → `{"status": "ok"}`
* `GET /api/ml/status` → whether the embedding model is loaded, the model name, any load error, and the active weights.

## Example

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/auth/login -H 'content-type: application/json' \
  -d '{"email":"demo@example.com","password":"DemoPass123"}' | python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -s -X POST localhost:8000/api/resumes/upload -H "Authorization: Bearer $TOKEN" -F file=@docs/samples/priya_verma_backend.pdf
curl -s -X POST localhost:8000/api/matching/analyze -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d '{"resume_id":1,"job_description":"Backend engineer with 2+ years of Python, FastAPI, PostgreSQL and Docker experience. Kubernetes is a plus."}'
```
