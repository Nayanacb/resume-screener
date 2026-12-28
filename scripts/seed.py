"""Seed the database with the demo job dataset and (optionally) demo/admin accounts.

    cd backend && python ../scripts/seed.py              # jobs + demo users
    cd backend && python ../scripts/seed.py --jobs-only
    cd backend && python ../scripts/seed.py --jobs path/to/more_jobs.json   # add more postings

Demo credentials are for LOCAL demonstration only; never seed them in production.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.models import User, UserProfile  # noqa: E402
from app.services.job_providers.base import PROVIDERS  # noqa: E402
from app.services.job_service import seed_jobs  # noqa: E402

DEMO_USERS = [
    ("demo@example.com", "Demo User", "DemoPass123", False),
    ("admin@example.com", "Admin User", "AdminPass123", True),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs-only", action="store_true")
    ap.add_argument("--jobs", type=Path, help="JSON file with additional job postings (same shape as sample_jobs.json)")
    ap.add_argument("--provider", default="sample", choices=list(PROVIDERS))
    args = ap.parse_args()
    db = SessionLocal()
    try:
        data = json.loads(args.jobs.read_text(encoding="utf-8")) if args.jobs else PROVIDERS[args.provider]().fetch()
        print(f"Jobs inserted: {seed_jobs(db, data)} (existing postings skipped)")
        if args.jobs_only:
            return
        if get_settings().is_production:
            print("Refusing to create demo accounts in production.")
            return
        for email, name, pw, admin in DEMO_USERS:
            if db.scalar(select(User).where(User.email == email)):
                print(f"User exists: {email}")
                continue
            u = User(email=email, full_name=name, hashed_password=hash_password(pw), is_verified=True, is_admin=admin)
            u.profile = UserProfile(headline="Demo account", location="Patna, India")
            db.add(u)
            db.commit()
            print(f"Created {'admin' if admin else 'user'}: {email} / {pw}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
