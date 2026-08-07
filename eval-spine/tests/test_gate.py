"""Unit tests for eval_spine.gate.deployment_gate."""
from __future__ import annotations

from eval_spine.config import Settings
from eval_spine.db.models import EvaluationRun
from eval_spine.gate.deployment_gate import evaluate_gate


def _settings(**overrides) -> Settings:
    defaults = dict(
        min_average_score=8.0,
        max_hallucination_rate=0.05,
        min_intent_accuracy=0.85,
        anthropic_api_key="test",
        openai_api_key="test",
    )
    defaults.update(overrides)
    return Settings(**defaults)


def _run(**overrides) -> EvaluationRun:
    defaults = dict(
        label="test-run",
        agent_model="claude-sonnet-4-6",
        judge_model="claude-sonnet-4-6",
        total_examples=35,
        average_llm_score=8.5,
        intent_accuracy=0.9,
        hallucination_rate=0.02,
        failed_count=1,
    )
    defaults.update(overrides)
    return EvaluationRun(**defaults)


def test_gate_passes_when_all_thresholds_met() -> None:
    decision = evaluate_gate(_run(), settings=_settings())
    assert decision.passed is True
    assert all(decision.checks.values())


def test_gate_blocks_on_low_average_score() -> None:
    decision = evaluate_gate(_run(average_llm_score=7.5), settings=_settings())
    assert decision.passed is False
    assert decision.checks["average_score"] is False
    assert "average score" in decision.reason


def test_gate_blocks_on_high_hallucination_rate() -> None:
    decision = evaluate_gate(_run(hallucination_rate=0.10), settings=_settings())
    assert decision.passed is False
    assert decision.checks["hallucination_rate"] is False


def test_gate_blocks_on_low_intent_accuracy() -> None:
    decision = evaluate_gate(_run(intent_accuracy=0.70), settings=_settings())
    assert decision.passed is False
    assert decision.checks["intent_accuracy"] is False


def test_gate_blocks_when_run_incomplete() -> None:
    decision = evaluate_gate(_run(average_llm_score=None), settings=_settings())
    assert decision.passed is False
    assert "not finished" in decision.reason


def test_gate_passes_with_zero_hallucination_rate() -> None:
    """Regression test: 0.0 is falsy in Python, so a naive `x or default`
    pattern would wrongly treat a perfect (zero) hallucination rate as
    missing data and substitute the worst-case default. Ensure that bug
    doesn't creep back in."""
    decision = evaluate_gate(_run(hallucination_rate=0.0), settings=_settings())
    assert decision.checks["hallucination_rate"] is True
    assert decision.passed is True


def test_gate_reports_multiple_failures() -> None:
    decision = evaluate_gate(
        _run(average_llm_score=5.0, hallucination_rate=0.5, intent_accuracy=0.1),
        settings=_settings(),
    )
    assert decision.passed is False
    assert decision.reason.count(";") == 2  # three failure reasons joined
