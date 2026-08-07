#!/usr/bin/env bash
# Initializes the database schema and seeds the golden dataset.
# Usage: ./scripts/init_db.py  (or: bash scripts/init_db.py)
set -euo pipefail

echo "Initializing Eval Spine database..."
eval-spine init-db

echo "Seeding golden dataset..."
eval-spine seed-dataset

echo "Done. Run 'eval-spine run-eval' to execute an evaluation, or 'uvicorn eval_spine.api.main:app --reload' to launch the dashboard."
