# Build from the repository root:  docker build -f backend/Dockerfile -t resume-screener-api .
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv
# CPU-only torch keeps the image small enough for free tiers
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch \
 && pip install -r backend/requirements.txt
COPY ml ml
COPY scripts scripts
COPY backend backend
RUN useradd -m appuser && mkdir -p /srv/backend/storage/uploads && chown -R appuser /srv/backend/storage
USER appuser
WORKDIR /srv/backend
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
