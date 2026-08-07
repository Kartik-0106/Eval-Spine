"""Unit tests for eval_spine.engine.metrics_calculator."""
from __future__ import annotations

from eval_spine.db.models import EvaluationResult
from eval_spine.engine.metrics_calculator import compute_aggregate_metrics


def _make_result(
    overall_score: float,
    passed: bool,
    intent_correct: bool = True,
    hallucination: bool = False,
) -> EvaluationResult:
    return EvaluationResult(
        run_id="run-1",
        golden_example_id="ex-1",
        agent_response="some response",
        agent_predicted_intent="billing",
        agent_structured_output={},
        intent_correct=intent_correct,
        accuracy_score=overall_score,
        correctness_score=overall_score,
        helpfulness_score=overall_score,
        tone_score=overall_score,
        hallucination_detected=hallucination,
        overall_score=overall_score,
        judge_reasoning="",
        passed=passed,
    )


def test_empty_results_return_zeroed_metrics() -> None:
    metrics = compute_aggregate_metrics([])
    assert metrics.total_examples == 0
    assert metrics.overall_accuracy == 0.0
    assert metrics.average_llm_score == 0.0


def test_all_passing_results() -> None:
    results = [_make_result(9.0, passed=True) for _ in range(5)]
    metrics = compute_aggregate_metrics(results)
    assert metrics.total_examples == 5
    assert metrics.overall_accuracy == 1.0
    assert metrics.average_llm_score == 9.0
    assert metrics.failed_count == 0
    assert metrics.hallucination_rate == 0.0


def test_mixed_results_compute_correct_ratios() -> None:
    results = [
        _make_result(9.0, passed=True, intent_correct=True, hallucination=False),
        _make_result(3.0, passed=False, intent_correct=False, hallucination=True),
        _make_result(7.0, passed=True, intent_correct=True, hallucination=False),
        _make_result(2.0, passed=False, intent_correct=True, hallucination=True),
    ]
    metrics = compute_aggregate_metrics(results)

    assert metrics.total_examples == 4
    assert metrics.overall_accuracy == 0.5          # 2/4 passed
    assert metrics.intent_accuracy == 0.75           # 3/4 correct intent
    assert metrics.hallucination_rate == 0.5         # 2/4 hallucinated
    assert metrics.average_llm_score == round((9 + 3 + 7 + 2) / 4, 4)
    assert metrics.failed_count == 2


def test_average_score_rounding() -> None:
    results = [_make_result(8.333, passed=True), _make_result(8.334, passed=True)]
    metrics = compute_aggregate_metrics(results)
    assert metrics.average_llm_score == round((8.333 + 8.334) / 2, 4)
