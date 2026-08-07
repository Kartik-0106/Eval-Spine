"""HTML dashboard routes. Renders server-side templates fed by the same
data used by the JSON API (see routes/evaluations.py)."""
from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from eval_spine.db.models import EvaluationResult, EvaluationRun
from eval_spine.db.session import get_db
from eval_spine.gate.deployment_gate import evaluate_gate

router = APIRouter()

_TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
templates = Jinja2Templates(directory=_TEMPLATES_DIR)


@router.get("/", response_class=HTMLResponse)
def dashboard_home(request: Request, session: Session = Depends(get_db)) -> HTMLResponse:
    runs = session.scalars(select(EvaluationRun).order_by(EvaluationRun.started_at.desc())).all()
    latest = runs[0] if runs else None
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"runs": runs, "latest": latest},
    )


@router.get("/runs/{run_id}", response_class=HTMLResponse)
def run_detail(request: Request, run_id: str, session: Session = Depends(get_db)) -> HTMLResponse:
    run = session.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")

    results = session.scalars(
        select(EvaluationResult)
        .options(joinedload(EvaluationResult.golden_example))
        .where(EvaluationResult.run_id == run_id)
        .order_by(EvaluationResult.overall_score.asc())
    ).all()

    decision = evaluate_gate(run)

    return templates.TemplateResponse(
        request,
        "run_detail.html",
        {"run": run, "results": results, "decision": decision},
    )
