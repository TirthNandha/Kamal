# ============================================================================
# Kamal — single-container image for Cloud Run.
# Stage 1 builds the React SPA; stage 2 runs FastAPI and serves the built SPA,
# so one container serves both the API and the UI. Listens on $PORT (Cloud Run).
# ============================================================================

# ---- Stage 1: build the frontend ----
FROM node:22-slim AS frontend
WORKDIR /frontend
# Pin pnpm to the same version we use locally (avoids corepack's newer default,
# whose supply-chain freshness policy rejects valid same-day transitive deps).
ENV COREPACK_DEFAULT_TO_LATEST=0
RUN corepack enable && corepack prepare pnpm@10.28.2 --activate
# Install deps first (cached unless manifests change).
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
# Build the production SPA.
COPY frontend/ ./
RUN pnpm build   # emits /frontend/dist

# ---- Stage 2: backend runtime ----
FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_ENV=production
WORKDIR /app

# Install Python deps first (cached unless requirements change).
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source.
COPY backend/ ./

# Copy the built SPA into the location FastAPI serves from (app/static).
COPY --from=frontend /frontend/dist ./app/static

# Run as a non-root user.
RUN useradd --create-home --uid 10001 appuser && chown -R appuser /app
USER appuser

# Cloud Run sends traffic to $PORT (defaults to 8080). uvicorn must bind it.
ENV PORT=8080
EXPOSE 8080
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
