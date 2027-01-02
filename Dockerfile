# Multi-stage build: stage 1 builds the frontend (Vite), stage 2 runs the FastAPI backend
# and serves that build from the same origin (see backend/app/main.py's serve_frontend()).
# The container's /app mirrors the repo's own backend/ + build/ sibling layout, since
# backend/app/core/config.py derives REPO_ROOT (and therefore where it looks for build/)
# relative to backend/'s own location — see FRONTEND_BUILD_DIR in backend/app/main.py.

# Built once on the runner's own platform: the output is static files, the same for every
# architecture, so the arm64 image doesn't need a second, QEMU-emulated Vite build.
FROM --platform=$BUILDPLATFORM node:22-slim AS frontend-builder
WORKDIR /app
COPY package.json package-lock.json ./
COPY frontend/package.json frontend/package.json
RUN npm ci
COPY frontend ./frontend
RUN npm run build --workspace=frontend

FROM python:3.12-slim
WORKDIR /app/backend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# tini is PID 1 (see ENTRYPOINT) so exited processes get reaped — without it, every
# health check Docker killed on timeout stayed behind as a zombie.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tini \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
COPY --from=frontend-builder /app/build /app/build
# Read at runtime by app/core/config.py's get_app_version() — package.json's "version" field
# is this app's single source of truth for its own displayed version (About page, header
# update-available check), so it needs to actually be present in the runtime image, not just
# the frontend-builder stage above.
COPY package.json /app/package.json
# The GPL asks for a copy of the license with every copy of the program.
COPY LICENSE /app/LICENSE

# Default DATABASE_URL (sqlite, see app/core/config.py) needs this directory to exist;
# it's also where the named volume in docker-compose.yml mounts, for persistence. uploads/
# (UPLOADS_DIR, app/services/upload_service.py) is the same story for uploaded cover images.
RUN mkdir -p db uploads \
    && chmod +x docker-entrypoint.sh \
    && useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app

# Stays root here — chown of db/uploads doesn't reliably survive a QEMU-emulated
# cross-arch build (see .github/workflows/release.yml's linux/arm64 build), so
# docker-entrypoint.sh re-chowns those two dirs at container start instead, then drops to
# appuser itself before exec'ing the app.

EXPOSE 8000

# Generous timeout/start period: starting Python alone can take several seconds on a busy
# Raspberry Pi, and a check Docker times out is reported unhealthy even when /healthz is fine.
HEALTHCHECK --interval=30s --timeout=20s --start-period=30s --retries=3 \
    CMD python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=5).status == 200 else 1)"

# -s (subreaper) keeps tini reaping even when it isn't PID 1, e.g. under `init: true`.
ENTRYPOINT ["tini", "-s", "--", "./docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
