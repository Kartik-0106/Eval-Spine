"""Pure functions that compute aggregate metrics from a list of results.

Kept separate from the evaluation engine (which handles orchestration/IO) so
these calculations are trivially unit-testable without any DB or LLM calls.
"""
from __future__ import annotations

from dataclasses import dataclass

from eval_spine.db.models import EvaluationResult


@dataclass(frozen=True)
class AggregateMetrics:
    total_examples: int
    overall_accuracy: float       # fraction of examples that "passed"
    intent_accuracy: float        # fraction with correct predicted intent
    average_llm_score: float      # mean overall_score, 0-10
    hallucination_rate: float     # fraction flagged as hallucinating
    failed_count: int


def compute_aggregate_metrics(results: list[EvaluationResult]) -> AggregateMetrics:
    """Compute aggregate run-level metrics from individual evaluation results."""
    total = len(results)
    if total == 0:
        return AggregateMetrics(
            total_examples=0,
            overall_accuracy=0.0,
            intent_accuracy=0.0,
            average_llm_score=0.0,
            hallucination_rate=0.0,
            failed_count=0,
        )

    passed = sum(1 for r in results if r.passed)
    correct_intents = sum(1 for r in results if r.intent_correct)
    hallucinations = sum(1 for r in results if r.hallucination_detected)
    total_score = sum(r.overall_score for r in results)
    failed = total - passed

    return AggregateMetrics(
        total_examples=total,
        overall_accuracy=round(passed / total, 4),
        intent_accuracy=round(correct_intents / total, 4),
        average_llm_score=round(total_score / total, 4),
        hallucination_rate=round(hallucinations / total, 4),
        failed_count=failed,
    )
