#!/usr/bin/env bash
# Fast, per-codespace finalize step (runs after the prebuild is restored).
# Keep this lightweight — no dependency installs happen here.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f ".env" ]; then
  echo "==> [postcreate] Creating .env from .env.example (fill in your real values)"
  cp .env.example .env
fi

# Safety net: if the prebuilt .venv is somehow absent, build it now.
if [ ! -d ".venv" ]; then
  echo "==> [postcreate] .venv missing — running setup.sh"
  bash .devcontainer/setup.sh
fi

echo "==> [postcreate] Ready. Start the app with:  ./run.sh"
