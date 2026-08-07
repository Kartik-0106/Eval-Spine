"""
Vercel serverless entrypoint.

Vercel's Python runtime (@vercel/python) looks for an ASGI/WSGI `app` object
in files under /api. This module just imports and re-exports the real
FastAPI app from the `eval_spine` package so Vercel can serve it.

IMPORTANT: see DEPLOYMENT.md for why only the read-only dashboard/API
(not full evaluation runs) should be deployed to Vercel's serverless
functions — long-running LLM-judge evaluation loops do not fit Vercel's
execution time limits. Run `eval-spine ci-gate` in GitHub Actions (already
configured in .github/workflows/eval-gate.yml) for the actual gate check.
"""
import os
import sys

# Make the `src/` layout importable without an editable install, since
# Vercel builds from a fresh checkout of the repo.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC = os.path.join(_ROOT, "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from eval_spine.api.main import app  # noqa: E402

# Vercel's Python runtime serves this `app` object directly (ASGI).
