#!/usr/bin/env bash
# ============================================================================
# Kamal — Cloud Run deploy script.
# Builds the single container (via Cloud Build) and deploys to Cloud Run.
#
# Prerequisites (done once — see README "Deployment" / Phase 6):
#   1. gcloud CLI installed and `gcloud auth login` completed.
#   2. A GCP project with billing enabled; required APIs enabled.
#   3. Secrets created in Secret Manager (or pass them as --set-env-vars).
#
# Usage:
#   PROJECT_ID=my-project ./deploy.sh
# ============================================================================
set -euo pipefail

# ---- Config (override via env vars) ----
SERVICE="${SERVICE:-kamal}"
REGION="${REGION:-asia-south1}"          # Mumbai (locked in plan)
PROJECT_ID="${PROJECT_ID:-}"

if [[ -z "${PROJECT_ID}" ]]; then
  echo "ERROR: set PROJECT_ID, e.g. PROJECT_ID=my-gcp-project ./deploy.sh" >&2
  exit 1
fi

echo ">> Deploying '${SERVICE}' to Cloud Run (project=${PROJECT_ID}, region=${REGION})"

gcloud config set project "${PROJECT_ID}"

# Build from source (uses the Dockerfile) and deploy. Public, unauthenticated URL.
# Phase 6 expands this with --set-secrets for GEMINI_API_KEY, OAuth, etc.
gcloud run deploy "${SERVICE}" \
  --source . \
  --region "${REGION}" \
  --allow-unauthenticated \
  --port 8080 \
  --cpu 1 \
  --memory 512Mi \
  --min-instances 0 \
  --max-instances 3 \
  --set-env-vars "APP_ENV=production"

echo ">> Done. Service URL:"
gcloud run services describe "${SERVICE}" --region "${REGION}" --format='value(status.url)'
