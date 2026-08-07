"""
Structured output schema for the LLM-as-a-Judge.

This is the Pydantic model that Pydantic AI forces the judge model's output
to conform to. Every field is required so the judge cannot skip a dimension,
and scores are constrained to the documented 0-10 scale.
"""
from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class JudgeVerdict(BaseModel):
    """Structured verdict produced by the LLM judge for one (candidate, reference) pair."""

    accuracy_score: float = Field(
        ..., ge=0, le=10, description="How factually accurate the response is vs. the reference."
    )
    correctness_score: float = Field(
        ..., ge=0, le=10, description="Whether the response correctly resolves the customer's request."
    )
    helpfulness_score: float = Field(
        ..., ge=0, le=10, description="How useful/actionable the response is for the customer."
    )
    tone_score: float = Field(
        ..., ge=0, le=10, description="Appropriateness of tone: empathetic, professional, on-brand."
    )
    hallucination_detected: bool = Field(
        ..., description="True if the response invents facts, policies, or details not grounded in context."
    )
    predicted_intent_match: bool = Field(
        ..., description="True if the agent's response reflects the correct customer intent."
    )
    reasoning: str = Field(
        ..., min_length=1, description="Brief justification for the scores (2-4 sentences)."
    )

    @model_validator(mode="after")
    def _hallucination_caps_scores(self) -> "JudgeVerdict":
        # A hallucinating response cannot be scored as fully accurate/correct;
        # this guards against judge inconsistency rather than trusting raw output blindly.
        if self.hallucination_detected:
            self.accuracy_score = min(self.accuracy_score, 4.0)
            self.correctness_score = min(self.correctness_score, 4.0)
        return self

    @property
    def overall_score(self) -> float:
        """Weighted composite score (0-10) used for the deployment gate."""
        weights = {
            "accuracy_score": 0.35,
            "correctness_score": 0.30,
            "helpfulness_score": 0.20,
            "tone_score": 0.15,
        }
        return round(
            sum(getattr(self, field) * weight for field, weight in weights.items()), 2
        )

    @property
    def passed(self) -> bool:
        """Per-example pass/fail: no hallucination and a reasonable composite score."""
        return (not self.hallucination_detected) and self.overall_score >= 6.0
