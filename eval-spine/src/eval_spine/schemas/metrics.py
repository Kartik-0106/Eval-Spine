"""Pydantic schemas for evaluation metrics, results, and API responses."""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, Field


class AgentOutput(BaseModel):
    """What the agent-under-test returns for one customer message."""

    response_text: str
    predicted_intent: str
    structured_output: dict = Field(default_factory=dict)


class EvaluationResultOut(BaseModel):
    """A single scored evaluation result, for API/dashboard consumption."""

    id: str
    golden_example_id: str
    external_id: str
    customer_message: str
    ideal_reply: str
    agent_response: str
    correct_intent: str
    agent_predicted_intent: str
    intent_correct: bool
    accuracy_score: float
    correctness_score: float
    helpfulness_score: float
    tone_score: float
    hallucination_detected: bool
    overall_score: float
    judge_reasoning: str
    passed: bool

    model_config = {"from_attributes": True}


class RunMetrics(BaseModel):
    """Aggregate metrics for one evaluation run."""

    run_id: str
    label: str
    agent_model: str
    judge_model: str
    started_at: dt.datetime
    finished_at: dt.datetime | None
    total_examples: int
    overall_accuracy: float = Field(..., description="Fraction of examples that passed (0-1).")
    intent_accuracy: float = Field(..., description="Fraction of correct intent predictions (0-1).")
    average_llm_score: float = Field(..., description="Mean overall judge score (0-10).")
    hallucination_rate: float = Field(..., description="Fraction of responses flagged as hallucinating.")
    failed_count: int
    gate_passed: bool | None
    gate_reason: str | None

    model_config = {"from_attributes": True}


class RunSummary(BaseModel):
    """Lightweight summary used in list views / trend charts."""

    run_id: str
    label: str
    started_at: dt.datetime
    average_llm_score: float
    overall_accuracy: float
    intent_accuracy: float
    hallucination_rate: float
    gate_passed: bool | None

    model_config = {"from_attributes": True}


class TrendPoint(BaseModel):
    run_id: str
    label: str
    started_at: dt.datetime
    average_llm_score: float
    intent_accuracy: float
    hallucination_rate: float
