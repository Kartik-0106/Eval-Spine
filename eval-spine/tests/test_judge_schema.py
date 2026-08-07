"""Unit tests for eval_spine.schemas.judge.JudgeVerdict."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from eval_spine.schemas.judge import JudgeVerdict


def _verdict(**overrides) -> JudgeVerdict:
    defaults = dict(
        accuracy_score=9.0,
        correctness_score=8.5,
        helpfulness_score=9.0,
        tone_score=8.0,
        hallucination_detected=False,
        predicted_intent_match=True,
        reasoning="Clear, accurate, and helpful response with a professional tone.",
    )
    defaults.update(overrides)
    return JudgeVerdict(**defaults)


def test_overall_score_is_weighted_composite() -> None:
    v = _verdict(accuracy_score=10, correctness_score=10, helpfulness_score=10, tone_score=10)
    assert v.overall_score == 10.0


def test_overall_score_weights_accuracy_and_correctness_more() -> None:
    v1 = _verdict(accuracy_score=10, correctness_score=10, helpfulness_score=0, tone_score=0)
    v2 = _verdict(accuracy_score=0, correctness_score=0, helpfulness_score=10, tone_score=10)
    assert v1.overall_score > v2.overall_score


def test_hallucination_caps_accuracy_and_correctness() -> None:
    v = _verdict(accuracy_score=10, correctness_score=10, hallucination_detected=True)
    assert v.accuracy_score <= 4.0
    assert v.correctness_score <= 4.0


def test_passed_requires_no_hallucination_and_min_score() -> None:
    good = _verdict()
    assert good.passed is True

    hallucinating = _verdict(hallucination_detected=True)
    assert hallucinating.passed is False

    low_score = _verdict(
        accuracy_score=2, correctness_score=2, helpfulness_score=2, tone_score=2
    )
    assert low_score.passed is False


def test_scores_out_of_range_are_rejected() -> None:
    with pytest.raises(ValidationError):
        _verdict(accuracy_score=11)
    with pytest.raises(ValidationError):
        _verdict(tone_score=-1)


def test_empty_reasoning_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _verdict(reasoning="")
