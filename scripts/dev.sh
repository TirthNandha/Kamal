#!/usr/bin/env bash
# ============================================================================
# Kamal — one-command local dev.
# Starts the FastAPI backend (:8000) and the Vite dev server (:5173) together.
# Open http://localhost:5173  (the Vite server proxies /api -> :8000).
# First run auto-creates the backend venv and installs all deps.
# ============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# --- Ensure backend venv + deps ---
if [[ ! -d backend/.venv ]]; then
  echo ">> Creating backend venv (python3.12) and installing deps..."
  python3.12 -m venv backend/.venv
  backend/.venv/bin/python -m pip install -q -U pip
  backend/.venv/bin/python -m pip install -q -r backend/requirements.txt
fi

# --- Ensure frontend deps ---
if [[ ! -d frontend/node_modules ]]; then
  echo ">> Installing frontend deps (pnpm)..."
  (cd frontend && pnpm install)
fi

# --- Start backend in the background ---
echo ">> Backend  -> http://localhost:8000  (docs at /docs)"
( cd backend && exec .venv/bin/uvicorn app.main:app --reload --port 8000 ) &
BACK_PID=$!

cleanup() {
  echo
  echo ">> Shutting down..."
  kill "$BACK_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Give the backend a moment, then start the frontend in the foreground.
echo ">> Frontend -> http://localhost:5173   <-- OPEN THIS"
cd frontend && pnpm dev
