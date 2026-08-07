"""Pydantic schemas describing golden dataset records (I/O layer, not ORM)."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class GoldenExampleSchema(BaseModel):
    """A single golden reference example used to evaluate the agent."""

    external_id: str = Field(..., description="Stable human-readable id, e.g. 'CS-001'")
    customer_message: str = Field(..., min_length=1)
    correct_intent: str = Field(..., min_length=1)
    ideal_reply: str = Field(..., min_length=1)
    expected_structured_output: dict[str, Any] = Field(default_factory=dict)
    category: str = Field(default="general")
    difficulty: Literal["easy", "medium", "hard"] = Field(default="medium")

    model_config = {"str_strip_whitespace": True}


class GoldenExampleOut(GoldenExampleSchema):
    """Golden example as returned from the database, with its id."""

    id: str
