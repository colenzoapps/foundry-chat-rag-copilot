#!/usr/bin/env bash
# Start the FastAPI backend (port 8000) and the Vite frontend (port 5173) together.
# Ctrl+C stops both.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [[ ! -x "$ROOT/backend/.venv/bin/uvicorn" ]]; then
  echo "Backend not installed. Run: cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi
if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
  echo "Frontend not installed. Run: cd frontend && npm install" >&2
  exit 1
fi

trap 'kill 0' EXIT INT TERM

(cd "$ROOT/backend" && .venv/bin/uvicorn app.main:app --port 8000 --reload) &
(cd "$ROOT/frontend" && npm run dev -- --port 5173) &

echo "Open http://localhost:5173"
wait
