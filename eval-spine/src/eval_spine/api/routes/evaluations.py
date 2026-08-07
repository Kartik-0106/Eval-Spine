"""
JSON API routes: evaluation runs, per-example results, and trend data.

These power the dashboard UI but are also a standalone REST API that CI
tooling, notebooks, or other services can query directly.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from eval_spine.db.models import EvaluationResult, EvaluationRun
from eval_spine.db.session import get_db
from eval_spine.engine.evaluation_engine import EvaluationEngine
from eval_spine.gate.deployment_gate import evaluate_gate
from eval_spine.golden_dataset.loader import load_all_examples
from eval_spine.schemas.golden_dataset import GoldenExampleOut
from eval_spine.schemas.metrics import EvaluationResultOut, RunMetrics, RunSummary, TrendPoint

router = APIRouter()


@router.get("/runs", response_model=list[RunSummary])
def list_runs(session: Session = Depends(get_db)) -> list[RunSummary]:
    runs = session.scalars(select(EvaluationRun).order_by(EvaluationRun.started_at.desc())).all()
    return [
        RunSummary(
            run_id=r.id,
            label=r.label,
            started_at=r.started_at,
            average_llm_score=r.average_llm_score or 0.0,
            overall_accuracy=r.overall_accuracy or 0.0,
            intent_accuracy=r.intent_accuracy or 0.0,
            hallucination_rate=r.hallucination_rate or 0.0,
            gate_passed=r.gate_passed,
        )
        for r in runs
    ]


@router.get("/runs/{run_id}", response_model=RunMetrics)
def get_run(run_id: str, session: Session = Depends(get_db)) -> RunMetrics:
    run = session.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    return _to_run_metrics(run)


def _to_run_metrics(run: EvaluationRun) -> RunMetrics:
    return RunMetrics(
        run_id=run.id,
        label=run.label,
        agent_model=run.agent_model,
        judge_model=run.judge_model,
        started_at=run.started_at,
        finished_at=run.finished_at,
        total_examples=run.total_examples,
        overall_accuracy=run.overall_accuracy or 0.0,
        intent_accuracy=run.intent_accuracy or 0.0,
        average_llm_score=run.average_llm_score or 0.0,
        hallucination_rate=run.hallucination_rate or 0.0,
        failed_count=run.failed_count,
        gate_passed=run.gate_passed,
        gate_reason=run.gate_reason,
    )


@router.get("/runs/{run_id}/results", response_model=list[EvaluationResultOut])
def get_run_results(run_id: str, session: Session = Depends(get_db)) -> list[EvaluationResultOut]:
    run = session.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")

    results = session.scalars(
        select(EvaluationResult)
        .options(joinedload(EvaluationResult.golden_example))
        .where(EvaluationResult.run_id == run_id)
    ).all()

    return [
        EvaluationResultOut(
            id=r.id,
            golden_example_id=r.golden_example_id,
            external_id=r.golden_example.external_id,
            customer_message=r.golden_example.customer_message,
            ideal_reply=r.golden_example.ideal_reply,
            agent_response=r.agent_response,
            correct_intent=r.golden_example.correct_intent,
            agent_predicted_intent=r.agent_predicted_intent,
            intent_correct=r.intent_correct,
            accuracy_score=r.accuracy_score,
            correctness_score=r.correctness_score,
            helpfulness_score=r.helpfulness_score,
            tone_score=r.tone_score,
            hallucination_detected=r.hallucination_detected,
            overall_score=r.overall_score,
            judge_reasoning=r.judge_reasoning,
            passed=r.passed,
        )
        for r in results
    ]


@router.get("/runs/{run_id}/gate")
def get_run_gate(run_id: str, session: Session = Depends(get_db)) -> dict:
    run = session.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    decision = evaluate_gate(run)
    return {"passed": decision.passed, "reason": decision.reason, "checks": decision.checks}


@router.get("/trends", response_model=list[TrendPoint])
def get_trends(limit: int = 20, session: Session = Depends(get_db)) -> list[TrendPoint]:
    runs = session.scalars(
        select(EvaluationRun)
        .where(EvaluationRun.finished_at.is_not(None))
        .order_by(EvaluationRun.started_at.asc())
        .limit(limit)
    ).all()
    return [
        TrendPoint(
            run_id=r.id,
            label=r.label,
            started_at=r.started_at,
            average_llm_score=r.average_llm_score or 0.0,
            intent_accuracy=r.intent_accuracy or 0.0,
            hallucination_rate=r.hallucination_rate or 0.0,
        )
        for r in runs
    ]


@router.get("/golden-dataset", response_model=list[GoldenExampleOut])
def list_golden_dataset(session: Session = Depends(get_db)) -> list[GoldenExampleOut]:
    examples = load_all_examples(session)
    return [
        GoldenExampleOut(
            id=e.id,
            external_id=e.external_id,
            customer_message=e.customer_message,
            correct_intent=e.correct_intent,
            ideal_reply=e.ideal_reply,
            expected_structured_output=e.expected_structured_output,
            category=e.category,
            difficulty=e.difficulty,
        )
        for e in examples
    ]


@router.post("/runs", response_model=RunMetrics, status_code=201)
def trigger_run(label: str | None = None, session: Session = Depends(get_db)) -> RunMetrics:
    """Trigger a new evaluation run synchronously and return its metrics.

    NOTE: this call blocks for the duration of the run (agent + judge calls
    across the whole dataset). For production use, wrap this in a background
    task queue (Celery/RQ) rather than calling it from a request handler
    directly; it's kept synchronous here for simplicity and CLI parity.
    """
    engine = EvaluationEngine(session)
    run = engine.run(label=label)
    decision = evaluate_gate(run)
    run.gate_passed = decision.passed
    run.gate_reason = decision.reason
    session.flush()
    return _to_run_metrics(run)
