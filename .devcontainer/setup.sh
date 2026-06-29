#!/usr/bin/env bash
# Dependency setup for NeuraChat.
# Run during the Codespaces PREBUILD (via onCreateCommand) so the .venv and all
# Python dependencies are baked into the prebuilt container image. On every
# subsequent codespace launch the environment is restored from the prebuild —
# nothing is installed from scratch.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"

echo "==> [setup] Creating virtual environment (.venv)"
if [ ! -d ".venv" ]; then
  "$PY" -m venv .venv
fi

echo "==> [setup] Installing Python dependencies"
./.venv/bin/pip install --quiet --upgrade pip
./.venv/bin/pip install --quiet -r requirements.txt -r agent/requirements.txt "botocore[crt]"

echo "==> [setup] Dependency install complete"
