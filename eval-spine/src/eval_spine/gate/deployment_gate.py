"""
Deployment Gate.

Given a completed EvaluationRun, decides whether deployment should be
allowed to proceed. Used both by the CLI (for GitHub Actions) and
programmatically by the API.

Gate criteria (all must pass):
  1. average_llm_score >= settings.min_average_score      (default 8.0 / 10)
  2. hallucination_rate <= settings.max_hallucination_rate (default 5%)
  3. intent_accuracy >= settings.min_intent_accuracy       (default 85%)
"""
from __future__ import annotations

from dataclasses import dataclass

from eval_spine.config import Settings, get_settings
from eval_spine.db.models import EvaluationRun
from eval_spine.logging_config import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class GateDecision:
    passed: bool
    reason: str
    checks: dict[str, bool]


def evaluate_gate(run: EvaluationRun, settings: Settings | None = None) -> GateDecision:
    """Apply deployment gate thresholds to a completed evaluation run."""
    settings = settings or get_settings()

    if run.average_llm_score is None:
        return GateDecision(
            passed=False,
            reason="Evaluation run has not finished; no metrics available.",
            checks={},
        )

    hallucination_rate = run.hallucination_rate if run.hallucination_rate is not None else 1.0
    intent_accuracy = run.intent_accuracy if run.intent_accuracy is not None else 0.0

    score_ok = run.average_llm_score >= settings.min_average_score
    hallucination_ok = hallucination_rate <= settings.max_hallucination_rate
    intent_ok = intent_accuracy >= settings.min_intent_accuracy

    checks = {
        "average_score": score_ok,
        "hallucination_rate": hallucination_ok,
        "intent_accuracy": intent_ok,
    }
    passed = all(checks.values())

    reasons = []
    if not score_ok:
        reasons.append(
            f"average score {run.average_llm_score:.2f} < required {settings.min_average_score:.2f}"
        )
    if not hallucination_ok:
        reasons.append(
            f"hallucination rate {hallucination_rate:.2%} > allowed {settings.max_hallucination_rate:.2%}"
        )
    if not intent_ok:
        reasons.append(
            f"intent accuracy {intent_accuracy:.2%} < required {settings.min_intent_accuracy:.2%}"
        )

    reason = "All gate checks passed." if passed else "; ".join(reasons)

    if passed:
        logger.info("Deployment gate PASSED for run %s: %s", run.id, reason)
    else:
        logger.warning("Deployment gate BLOCKED for run %s: %s", run.id, reason)

    return GateDecision(passed=passed, reason=reason, checks=checks)
