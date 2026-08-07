"""
Evaluation Engine.

Orchestrates: pulling the golden dataset -> running the agent-under-test on
each example -> scoring each (agent_response, ideal_reply) pair with the
LLM judge -> persisting results -> computing aggregate metrics for the run.
"""
from __future__ import annotations

import asyncio
import datetime as dt

from sqlalchemy.orm import Session

from eval_spine.agent.target_agent import SupportAgent, get_agent
from eval_spine.config import Settings, get_settings
from eval_spine.db.models import EvaluationResult, EvaluationRun, GoldenExample
from eval_spine.engine.metrics_calculator import compute_aggregate_metrics
from eval_spine.golden_dataset.loader import load_all_examples
from eval_spine.judge.llm_judge import JudgeInput, LLMJudge, get_judge
from eval_spine.logging_config import get_logger

logger = get_logger(__name__)


class EvaluationEngine:
    """Runs the full evaluation pipeline against the golden dataset."""

    def __init__(
        self,
        session: Session,
        agent: SupportAgent | None = None,
        judge: LLMJudge | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self.agent = agent or get_agent()
        self.judge = judge or get_judge()

    def run(self, label: str | None = None) -> EvaluationRun:
        """Run the agent + judge over the whole golden dataset, synchronously."""
        return asyncio.run(self.run_async(label))

    async def run_async(self, label: str | None = None) -> EvaluationRun:
        examples = load_all_examples(self.session)
        if not examples:
            raise ValueError(
                "Golden dataset is empty. Run `eval-spine seed-dataset` before evaluating."
            )

        run = EvaluationRun(
            label=label or self.settings.eval_run_label,
            agent_model=self.settings.agent_model,
            judge_model=self.settings.judge_model,
            total_examples=len(examples),
        )
        self.session.add(run)
        self.session.flush()

        logger.info("Starting evaluation run %s over %d examples.", run.id, len(examples))

        semaphore = asyncio.Semaphore(self.settings.eval_concurrency)
        results = await asyncio.gather(
            *(self._evaluate_one(example, run.id, semaphore) for example in examples)
        )

        for result in results:
            self.session.add(result)
        self.session.flush()

        metrics = compute_aggregate_metrics(results)
        run.overall_accuracy = metrics.overall_accuracy
        run.intent_accuracy = metrics.intent_accuracy
        run.average_llm_score = metrics.average_llm_score
        run.hallucination_rate = metrics.hallucination_rate
        run.failed_count = metrics.failed_count
        run.finished_at = dt.datetime.now(dt.timezone.utc)

        self.session.flush()
        logger.info(
            "Evaluation run %s complete: avg_score=%.2f accuracy=%.2f intent_acc=%.2f hallucination=%.2f",
            run.id, metrics.average_llm_score, metrics.overall_accuracy,
            metrics.intent_accuracy, metrics.hallucination_rate,
        )
        return run

    async def _evaluate_one(
        self, example: GoldenExample, run_id: str, semaphore: asyncio.Semaphore
    ) -> EvaluationResult:
        async with semaphore:
            try:
                agent_output = await asyncio.to_thread(self.agent.respond, example.customer_message)
            except Exception as exc:  # noqa: BLE001 - we want to record any agent failure as a result
                logger.error("Agent failed on example %s: %s", example.external_id, exc)
                return self._failure_result(example, run_id, str(exc))

            try:
                verdict = await self.judge.judge(
                    JudgeInput(
                        customer_message=example.customer_message,
                        correct_intent=example.correct_intent,
                        reference_reply=example.ideal_reply,
                        candidate_response=agent_output.response_text,
                        candidate_predicted_intent=agent_output.predicted_intent,
                    )
                )
            except Exception as exc:  # noqa: BLE001
                logger.error("Judge failed on example %s: %s", example.external_id, exc)
                return self._failure_result(example, run_id, str(exc), agent_output.response_text)

            intent_correct = (
                agent_output.predicted_intent.strip().lower() == example.correct_intent.strip().lower()
            ) or verdict.predicted_intent_match

            return EvaluationResult(
                run_id=run_id,
                golden_example_id=example.id,
                agent_response=agent_output.response_text,
                agent_predicted_intent=agent_output.predicted_intent,
                agent_structured_output=agent_output.structured_output,
                intent_correct=intent_correct,
                accuracy_score=verdict.accuracy_score,
                correctness_score=verdict.correctness_score,
                helpfulness_score=verdict.helpfulness_score,
                tone_score=verdict.tone_score,
                hallucination_detected=verdict.hallucination_detected,
                overall_score=verdict.overall_score,
                judge_reasoning=verdict.reasoning,
                passed=verdict.passed,
            )

    @staticmethod
    def _failure_result(
        example: GoldenExample, run_id: str, error: str, partial_response: str = ""
    ) -> EvaluationResult:
        """Record a hard failure (agent or judge error) as a zero-scored, failed result."""
        return EvaluationResult(
            run_id=run_id,
            golden_example_id=example.id,
            agent_response=partial_response or f"[ERROR] {error}",
            agent_predicted_intent="error",
            agent_structured_output={},
            intent_correct=False,
            accuracy_score=0.0,
            correctness_score=0.0,
            helpfulness_score=0.0,
            tone_score=0.0,
            hallucination_detected=False,
            overall_score=0.0,
            judge_reasoning=f"Evaluation pipeline error: {error}",
            passed=False,
        )
