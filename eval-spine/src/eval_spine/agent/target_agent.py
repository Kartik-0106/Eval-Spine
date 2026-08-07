"""
The "agent under test".

This module defines the interface the Evaluation Engine expects from any
customer-support agent, plus a default implementation that calls an LLM
directly. In a real deployment, swap `LLMBackedAgent` for a client that
calls your actual production agent (an internal API, a LangGraph app, etc.)
— the engine only depends on the `SupportAgent` protocol below.
"""
from __future__ import annotations

import json
from typing import Protocol

from anthropic import Anthropic
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from eval_spine.config import LLMProvider, Settings, get_settings
from eval_spine.logging_config import get_logger
from eval_spine.schemas.metrics import AgentOutput

logger = get_logger(__name__)

_SYSTEM_PROMPT = """You are a customer support agent for a SaaS product. \
Given a customer's message, respond helpfully, accurately, and with an \
empathetic, professional tone. Then classify the customer's intent using a \
short snake_case label (e.g. "billing_duplicate_charge", "shipping_delay_inquiry").

Respond ONLY with a JSON object with exactly these keys:
{
  "response_text": "<your reply to the customer>",
  "predicted_intent": "<snake_case intent label>",
  "structured_output": {"action": "<primary action you would take>"}
}
No markdown fences, no commentary — JSON only."""


class SupportAgent(Protocol):
    """Interface the Evaluation Engine expects from any agent under test."""

    def respond(self, customer_message: str) -> AgentOutput: ...


class LLMBackedAgent:
    """Default agent-under-test implementation, backed by an LLM API call."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._anthropic_client: Anthropic | None = None
        self._openai_client: OpenAI | None = None

    def _get_anthropic(self) -> Anthropic:
        if self._anthropic_client is None:
            self._anthropic_client = Anthropic(api_key=self.settings.anthropic_api_key)
        return self._anthropic_client

    def _get_openai(self) -> OpenAI:
        if self._openai_client is None:
            self._openai_client = OpenAI(api_key=self.settings.openai_api_key)
        return self._openai_client

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
    def respond(self, customer_message: str) -> AgentOutput:
        """Generate the agent's reply, predicted intent, and structured output."""
        raw = (
            self._respond_anthropic(customer_message)
            if self.settings.agent_provider == LLMProvider.anthropic
            else self._respond_openai(customer_message)
        )
        return self._parse(raw)

    def _respond_anthropic(self, customer_message: str) -> str:
        client = self._get_anthropic()
        message = client.messages.create(
            model=self.settings.agent_model,
            max_tokens=800,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": customer_message}],
        )
        return "".join(block.text for block in message.content if block.type == "text")

    def _respond_openai(self, customer_message: str) -> str:
        client = self._get_openai()
        completion = client.chat.completions.create(
            model=self.settings.agent_model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": customer_message},
            ],
            response_format={"type": "json_object"},
        )
        return completion.choices[0].message.content or "{}"

    @staticmethod
    def _parse(raw: str) -> AgentOutput:
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            data = json.loads(cleaned)
            return AgentOutput(
                response_text=data.get("response_text", ""),
                predicted_intent=data.get("predicted_intent", "unknown"),
                structured_output=data.get("structured_output", {}),
            )
        except (json.JSONDecodeError, TypeError) as exc:
            logger.warning("Agent output failed to parse as JSON, falling back to raw text: %s", exc)
            return AgentOutput(response_text=raw, predicted_intent="unknown", structured_output={})


def get_agent() -> SupportAgent:
    """Factory returning the configured agent-under-test."""
    return LLMBackedAgent()
