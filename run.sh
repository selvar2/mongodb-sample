#!/usr/bin/env bash
# NeuraChat — one-command local run.
# Creates a virtualenv, installs deps, and starts the web app on http://localhost:8000
set -euo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"

if [ ! -d ".venv" ]; then
  echo "==> Creating virtual environment (.venv)"
  "$PY" -m venv .venv
fi

echo "==> Installing dependencies"
./.venv/bin/pip install --quiet --upgrade pip
./.venv/bin/pip install --quiet -r requirements.txt "botocore[crt]"

if [ ! -f ".env" ]; then
  echo "!! No .env found. Copy .env.example to .env and fill in your values:"
  echo "     cp .env.example .env"
  exit 1
fi

echo "==> Starting NeuraChat on http://localhost:8000  (Ctrl+C to stop)"
exec ./.venv/bin/uvicorn web.server:app --host 0.0.0.0 --port 8000
