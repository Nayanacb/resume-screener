# Database

PostgreSQL 14+ (developed on 16), accessed through SQLAlchemy 2.0. The schema is created **only** by
Alembic migrations (`backend/migrations/versions/0001_initial_schema.py`).

```bash
cd backend
alembic upgrade head        # create / upgrade
alembic downgrade base      # drop everything (development only)
alembic revision --autogenerate -m "describe change"   # after editing app/models
```

## Entity-relationship overview

```
users 1─1 user_profiles
users 1─* resumes 1─1 parsed_resume_data
               └─* resume_skills
users 1─* match_results *─1 resumes
               │      *─0..1 job_postings
               └─* match_skill_breakdown
users 1─* bookmarks *─1 job_postings 1─* job_skills
users 1─* email_verification_tokens
users 1─* password_reset_tokens
revoked_tokens (JWT IDs revoked by logout)
```

## Tables

| Table | Purpose | Key columns / constraints |
|-------|---------|---------------------------|
| `users` | Accounts | `email` UNIQUE + index; `hashed_password` (Argon2id); `is_verified`, `is_admin`, `is_active`; `token_version` (bumped on password change/reset to invalidate all JWTs) |
| `user_profiles` | Profile details | `user_id` UNIQUE FK → users (CASCADE); headline, phone, location, bio, desired_role, linkedin_url, github_url |
| `resumes` | One row per uploaded file / version | FK `user_id` (CASCADE, indexed); `lineage_id` groups versions; UNIQUE(`user_id`,`lineage_id`,`version`); `stored_filename` (random UUID, never exposed); `file_type`, `file_size`, `status`, `raw_text`, `page_count`, `parse_ms`; index (`user_id`,`created_at`) |
| `parsed_resume_data` | Structured extraction | `resume_id` UNIQUE FK (CASCADE); name, email, phone, summary; JSONB `education`, `experience`, `internships`, `projects`, `certifications`, `achievements`, `links`; `total_experience_months`, `internship_months`, `highest_degree`; JSONB `original_extraction` (immutable parser snapshot); `is_edited`, `edited_at` |
| `resume_skills` | Normalised skills per resume | FK `resume_id` (CASCADE); `name` (indexed), `category`, `source` (`parsed`/`manual`); UNIQUE(`resume_id`,`name`) |
| `job_postings` | Job catalogue | title (indexed), company, location (indexed), employment_type, experience_min/max/level, summary, description, apply_url, `source`, `external_id` (for future providers), `is_sample`, `is_active`, `created_by_id` FK (SET NULL); CHECK experience_min ≥ 0; index (`is_active`,`employment_type`) |
| `job_skills` | Skills per job | FK `job_id` (CASCADE); `name` (indexed), `is_required`; UNIQUE(`job_id`,`name`) |
| `match_results` | Every analysis | FK `user_id`, `resume_id` (CASCADE), `job_posting_id` (SET NULL); job_title, company, job_description; overall/semantic/skill/experience/education scores; `method`; JSONB `analysis` (strengths, suggestions, explanation, weights, details); `duration_ms`; index (`user_id`,`created_at`) |
| `match_skill_breakdown` | Per-skill outcome of a match | FK `match_id` (CASCADE); skill, status (`matched`/`partial`/`missing`), importance (`required`/`preferred`), matched_with |
| `bookmarks` | Saved jobs | FK `user_id`, `job_id` (CASCADE); UNIQUE(`user_id`,`job_id`) |
| `email_verification_tokens`, `password_reset_tokens` | One-time tokens | FK `user_id`; `token_hash` UNIQUE (SHA-256 — raw tokens are never stored); `expires_at` (24 h / 1 h); `used_at` |
| `revoked_tokens` | Logout support | `jti` PK, `expires_at` (indexed, rows can be purged after expiry) |

All timestamps are `TIMESTAMP WITH TIME ZONE`, with `created_at`/`updated_at` where meaningful.

## Data isolation

Every query for user-owned data filters on `user_id = current_user.id` (see
`resume_service.get_owned_resume`, `matching._owned_match`, bookmark queries). Requests for another
user's resource return **404** (not 403) so resource IDs are not disclosed. Automated tests in
`backend/tests/test_resumes.py` and `test_matching_jobs.py` verify this.

## Versioning

Uploading with `replaces_id` creates a new `resumes` row in the same lineage with `version + 1`; old
versions and their analyses are kept. Manual edits update `parsed_resume_data` but the parser's original
output is preserved in `original_extraction`.

## Seeding

```bash
cd backend
python ../scripts/seed.py                  # 36 sample jobs + demo/admin users (development only)
python ../scripts/seed.py --jobs-only
python ../scripts/seed.py --jobs my_jobs.json   # add more postings (same JSON shape)
```
