"""Seed the preview SQLite DB with golden data + sample evaluation runs."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from eval_spine.db.models import EvaluationResult, EvaluationRun, GoldenExample
from eval_spine.db.session import init_db, session_scope
from eval_spine.golden_dataset.loader import seed_golden_dataset

init_db()

with session_scope() as session:
    n = seed_golden_dataset(session)
    print(f"Seeded {n} golden examples")

    examples = list(session.query(GoldenExample).order_by(GoldenExample.external_id))

    # Create 3 sample evaluation runs with realistic metrics
    run_specs = [
        {
            "label": "baseline-gpt-4o",
            "agent_model": "gpt-4o",
            "judge_model": "claude-sonnet-4-5",
            "avg": 8.1,
            "acc": 0.85,
            "intent": 0.90,
            "halluc": 0.05,
            "failed": 0,
            "gate": True,
            "days_ago": 6,
        },
        {
            "label": "candidate-claude-3.7",
            "agent_model": "claude-3.7-sonnet",
            "judge_model": "claude-sonnet-4-5",
            "avg": 8.7,
            "acc": 0.90,
            "intent": 0.95,
            "halluc": 0.03,
            "failed": 0,
            "gate": True,
            "days_ago": 3,
        },
        {
            "label": "candidate-gpt-4o-mini",
            "agent_model": "gpt-4o-mini",
            "judge_model": "claude-sonnet-4-5",
            "avg": 6.9,
            "acc": 0.70,
            "intent": 0.75,
            "halluc": 0.15,
            "failed": 1,
            "gate": False,
            "days_ago": 1,
        },
    ]

    for spec in run_specs:
        started = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=spec["days_ago"])
        run = EvaluationRun(
            label=spec["label"],
            agent_model=spec["agent_model"],
            judge_model=spec["judge_model"],
            total_examples=len(examples),
            overall_accuracy=spec["acc"],
            intent_accuracy=spec["intent"],
            average_llm_score=spec["avg"],
            hallucination_rate=spec["halluc"],
            failed_count=spec["failed"],
            gate_passed=spec["gate"],
            started_at=started,
            finished_at=started + dt.timedelta(minutes=4),
        )
        session.add(run)
        session.flush()

        # Create per-example results for the latest run
        if spec["days_ago"] == 1:
            for i, ex in enumerate(examples):
                passed = i % 5 != 0  # ~80% pass rate
                score = 8.0 if passed else 4.0
                session.add(
                    EvaluationResult(
                        run_id=run.id,
                        golden_example_id=ex.id,
                        agent_response=f"Sample agent response for {ex.external_id}",
                        agent_predicted_intent=ex.correct_intent if passed else "wrong_intent",
                        agent_structured_output={},
                        intent_correct=passed,
                        accuracy_score=score,
                        correctness_score=score,
                        helpfulness_score=score,
                        tone_score=score,
                        hallucination_detected=not passed,
                        overall_score=score,
                        judge_reasoning="Sample judge reasoning for preview.",
                        passed=passed,
                    )
                )

    print("Sample runs created")