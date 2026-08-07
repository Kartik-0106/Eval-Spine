#!/usr/bin/env bash
# Launches the FastAPI dashboard locally with auto-reload.
set -euo pipefail
uvicorn eval_spine.api.main:app --reload --host "${APP_HOST:-0.0.0.0}" --port "${APP_PORT:-8000}"
