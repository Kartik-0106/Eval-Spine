"""
LLM-as-a-Judge.

Uses Pydantic AI to force the judge model (Claude or GPT) to return a
structured `JudgeVerdict`, comparing the agent's candidate response against
the golden reference reply across accuracy, correctness, helpfulness, tone,
and hallucination.
"""
from __future__ import annotations

from dataclasses import dataclass

from pydantic_ai import Agent
from tenacity import retry, stop_after_attempt, wait_exponential

from eval_spine.config import LLMProvider, Settings, get_settings
from eval_spine.logging_config import get_logger
from eval_spine.schemas.judge import JudgeVerdict

logger = get_logger(__name__)

_JUDGE_INSTRUCTIONS = """You are an impartial, rigorous evaluator of AI customer-support \
responses. You will be given:
  1. The original customer message
  2. The correct/expected intent
  3. A reference "ideal" reply written by a human expert
  4. The AI agent's candidate response and its predicted intent

Score the candidate response on FIVE dimensions, each 0-10:
  - accuracy_score: factual correctness relative to the reference reply and context.
  - correctness_score: whether it actually resolves what the customer asked for.
  - helpfulness_score: how actionable and useful it is for the customer.
  - tone_score: professionalism, empathy, and appropriateness.

Also determine:
  - hallucination_detected: true if the candidate invents facts, policies, prices,
    order details, or capabilities not supported by the reference or customer message.
  - predicted_intent_match: true if the agent's predicted intent matches the expected intent.

Be strict and consistent. A generic, evasive, or unhelpful reply should score low on
helpfulness even if it isn't factually wrong. A confident but fabricated detail
(e.g. inventing a refund amount or policy) must be flagged as a hallucination.

Provide brief, specific reasoning (2-4 sentences) referencing what was and wasn't done well."""


def _model_id(settings: Settings) -> str:
    """Translate our config into a Pydantic AI model identifier string."""
    if settings.judge_provider == LLMProvider.anthropic:
        return f"anthropic:{settings.judge_model}"
    return f"openai:{settings.judge_model}"


@dataclass
class JudgeInput:
    customer_message: str
    correct_intent: str
    reference_reply: str
    candidate_response: str
    candidate_predicted_intent: str


class LLMJudge:
    """Wraps a Pydantic AI agent configured to emit `JudgeVerdict` objects."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._agent: Agent[None, JudgeVerdict] = Agent(
            _model_id(self.settings),
            output_type=JudgeVerdict,
            system_prompt=_JUDGE_INSTRUCTIONS,
            retries=2,
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
    async def judge(self, item: JudgeInput) -> JudgeVerdict:
        """Run the judge model on a single (candidate, reference) pair."""
        prompt = (
            f"CUSTOMER MESSAGE:\n{item.customer_message}\n\n"
            f"EXPECTED INTENT:\n{item.correct_intent}\n\n"
            f"REFERENCE (IDEAL) REPLY:\n{item.reference_reply}\n\n"
            f"CANDIDATE RESPONSE (from the agent under evaluation):\n{item.candidate_response}\n\n"
            f"CANDIDATE PREDICTED INTENT:\n{item.candidate_predicted_intent}\n\n"
            "Evaluate the candidate response now."
        )
        result = await self._agent.run(prompt)
        verdict = result.output
        logger.debug("Judge verdict: overall=%.2f hallucination=%s", verdict.overall_score, verdict.hallucination_detected)
        return verdict


def get_judge() -> LLMJudge:
    """Factory returning the configured LLM judge."""
    return LLMJudge()
