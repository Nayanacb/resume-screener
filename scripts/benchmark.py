"""Measure parse/match latency and behaviour under concurrent load against a RUNNING backend.

    python scripts/benchmark.py --base http://localhost:8000 --email demo@example.com --password DemoPass123 --concurrency 100

Results depend entirely on the hardware; report the numbers you measure, not targets.
"""
import argparse
import asyncio
import statistics
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
JD = ("Backend Engineer. Requirements: 2+ years of experience with Python, FastAPI, PostgreSQL, Docker and REST APIs. "
      "Bachelor's degree in Computer Science. Nice to have: Kubernetes, Redis, AWS.")


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--email", default="demo@example.com")
    ap.add_argument("--password", default="DemoPass123")
    ap.add_argument("--concurrency", type=int, default=100)
    a = ap.parse_args()
    async with httpx.AsyncClient(base_url=a.base, timeout=120) as c:
        tok = (await c.post("/api/auth/login", json={"email": a.email, "password": a.password})).json()["access_token"]
        h = {"Authorization": f"Bearer {tok}"}
        upload_ms, rid = [], None
        for name in ["priya_verma_backend.pdf", "rahul_kumar_ml.docx", "priya_verma_backend.docx", "rahul_kumar_ml.pdf"]:
            data = (ROOT / "docs" / "samples" / name).read_bytes()
            t = time.perf_counter()
            r = await c.post("/api/resumes/upload", headers=h, files={"file": (name, data)})
            upload_ms.append((time.perf_counter() - t) * 1000)
            rid = rid or r.json()["id"]
        print(f"Upload+parse (n={len(upload_ms)}): median {statistics.median(upload_ms):.0f} ms, max {max(upload_ms):.0f} ms")

        match_ms = []
        for _ in range(10):
            t = time.perf_counter()
            r = await c.post("/api/matching/analyze", headers=h, json={"resume_id": rid, "job_description": JD})
            match_ms.append((time.perf_counter() - t) * 1000)
        print(f"Match analysis (n=10): median {statistics.median(match_ms):.0f} ms, max {max(match_ms):.0f} ms  [{r.json()['method']}]")

        async def one(path):
            t = time.perf_counter()
            r = await c.get(path, headers=h)
            return r.status_code, (time.perf_counter() - t) * 1000

        for path in ["/api/dashboard/summary", "/api/jobs/recommended?resume_id=%d" % rid]:
            t0 = time.perf_counter()
            res = await asyncio.gather(*[one(path) for _ in range(a.concurrency)])
            wall = time.perf_counter() - t0
            lat = [ms for _, ms in res]
            ok = sum(1 for s, _ in res if s == 200)
            print(f"{a.concurrency} concurrent GET {path.split('?')[0]}: {ok}/{len(res)} OK, p50 {pct(lat, 50):.0f} ms, "
                  f"p95 {pct(lat, 95):.0f} ms, wall {wall:.2f}s")
        for rr in (await c.get("/api/resumes", headers=h)).json():
            if rr["id"] != rid:
                await c.delete(f"/api/resumes/{rr['id']}", headers=h)


if __name__ == "__main__":
    asyncio.run(main())
