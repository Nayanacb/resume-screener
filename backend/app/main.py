import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import admin, auth, dashboard, history, jobs, matching, resumes, users
from app.core.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
settings = get_settings()

@asynccontextmanager
async def lifespan(_: FastAPI):
    # Load the embedding model (or settle on the TF-IDF fallback) in the background at startup,
    # so the first user request doesn't pay the model-loading cost. Skipped in tests.
    if settings.ENVIRONMENT != "test":
        from app.services.ml_engine import warmup
        threading.Thread(target=warmup, daemon=True).start()
    yield


app = FastAPI(
    lifespan=lifespan,
    title=settings.APP_NAME,
    version="1.0.0",
    description="Upload resumes, extract structured data, score resume/job fit with a hybrid "
                "(sentence-embedding + TF-IDF + skills + experience + education) explainable engine, "
                "and get ranked job recommendations.",
)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    return resp


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """Consistent error shape: {"detail": "<first human readable message>", "errors": [...]}."""
    errors = []
    for e in exc.errors():
        loc = ".".join(str(p) for p in e.get("loc", []) if p not in ("body", "query", "path"))
        msg = str(e.get("msg", "Invalid value")).removeprefix("Value error, ")
        errors.append({"field": loc, "message": msg})
    first = errors[0] if errors else {"field": "", "message": "Invalid request"}
    detail = first["message"] if not first["field"] or first["field"] == "" else f"{first['field']}: {first['message']}"
    return JSONResponse(status_code=422, content={"detail": detail, "errors": errors})


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    logging.getLogger("app").exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "An unexpected error occurred. Please try again."})


for r in (auth.router, users.router, resumes.router, matching.router, jobs.router, dashboard.router, history.router,
          admin.router):
    app.include_router(r)


@app.get("/api/health", tags=["Meta"])
def health():
    return {"status": "ok"}


@app.get("/api/ml/status", tags=["Meta"])
def ml_status():
    """Reports whether the sentence-transformer model is loaded or the TF-IDF fallback is in use."""
    from app.services.ml_engine import get_engine, warmup
    st = warmup()
    return {**st, "weights": get_engine().weights}
