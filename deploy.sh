#!/usr/bin/env bash
# ============================================================================
# Kamal — Cloud Run deploy.
# Builds the single container with Cloud Build and deploys it to Cloud Run,
# passing all required env vars. See DEPLOYMENT.md for the full, first-time setup.
#
# Required env vars:
#   PROJECT_ID       your GCP project id
#   GEMINI_API_KEY   your Google AI Studio key
# Optional env vars:
#   REGION (default asia-south1), SERVICE (default kamal), STORE_BACKEND (memory|firestore),
#   SECRET_KEY, TOKEN_ENCRYPTION_KEY (auto-generated if unset),
#   GOOGLE_OAUTH_CLIENT_ID, GOOGLE_OAUTH_CLIENT_SECRET, OAUTH_REDIRECT_URI, GOOGLE_CLOUD_PROJECT
#
# Usage:
#   PROJECT_ID=my-proj GEMINI_API_KEY=xxx ./deploy.sh
# ============================================================================
set -euo pipefail

SERVICE="${SERVICE:-kamal}"
REGION="${REGION:-asia-south1}"
: "${PROJECT_ID:?ERROR: set PROJECT_ID, e.g. PROJECT_ID=my-proj GEMINI_API_KEY=xxx ./deploy.sh}"
: "${GEMINI_API_KEY:?ERROR: set GEMINI_API_KEY (https://aistudio.google.com/apikey)}"

# Auto-generate security secrets if the caller didn't provide them.
SECRET_KEY="${SECRET_KEY:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')}"
TOKEN_ENCRYPTION_KEY="${TOKEN_ENCRYPTION_KEY:-$(python3 -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())' 2>/dev/null || true)}"
STORE_BACKEND="${STORE_BACKEND:-memory}"

echo ">> Deploying '${SERVICE}' to Cloud Run (project=${PROJECT_ID}, region=${REGION}, store=${STORE_BACKEND})"
gcloud config set project "${PROJECT_ID}" >/dev/null

# Assemble env vars (none of our values contain commas).
ENVVARS="APP_ENV=production,DEMO_MODE=true,STORE_BACKEND=${STORE_BACKEND},GEMINI_API_KEY=${GEMINI_API_KEY},SECRET_KEY=${SECRET_KEY}"
[ -n "${TOKEN_ENCRYPTION_KEY}" ] && ENVVARS="${ENVVARS},TOKEN_ENCRYPTION_KEY=${TOKEN_ENCRYPTION_KEY}"
[ -n "${GOOGLE_CLOUD_PROJECT:-}" ] && ENVVARS="${ENVVARS},GOOGLE_CLOUD_PROJECT=${GOOGLE_CLOUD_PROJECT}"
[ -n "${GOOGLE_OAUTH_CLIENT_ID:-}" ] && ENVVARS="${ENVVARS},GOOGLE_OAUTH_CLIENT_ID=${GOOGLE_OAUTH_CLIENT_ID}"
[ -n "${GOOGLE_OAUTH_CLIENT_SECRET:-}" ] && ENVVARS="${ENVVARS},GOOGLE_OAUTH_CLIENT_SECRET=${GOOGLE_OAUTH_CLIENT_SECRET}"
[ -n "${OAUTH_REDIRECT_URI:-}" ] && ENVVARS="${ENVVARS},OAUTH_REDIRECT_URI=${OAUTH_REDIRECT_URI}"

gcloud run deploy "${SERVICE}" \
  --source . \
  --region "${REGION}" \
  --allow-unauthenticated \
  --port 8080 \
  --cpu 1 \
  --memory 512Mi \
  --min-instances 0 \
  --max-instances 3 \
  --set-env-vars "${ENVVARS}"

URL="$(gcloud run services describe "${SERVICE}" --region "${REGION}" --format='value(status.url)')"
echo ""
echo ">> Deployed: ${URL}"
echo ">> If using Google OAuth, set the redirect URI on your OAuth client to:"
echo "     ${URL}/api/auth/callback"
echo "   then redeploy with OAUTH_REDIRECT_URI=${URL}/api/auth/callback"
