"""
SQLAlchemy ORM models.

Schema overview
----------------
golden_examples      -> the curated golden dataset (customer conversations)
evaluation_runs       -> one row per execution of the evaluation engine (a "batch")
evaluation_results    -> one row per (run, golden_example) pair, with judge scores
"""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def _uuid_str() -> str:
    return str(uuid.uuid4())


class GoldenExample(Base):
    """A single reference customer-support conversation in the golden dataset."""

    __tablename__ = "golden_examples"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    external_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    customer_message: Mapped[str] = mapped_column(Text, nullable=False)
    correct_intent: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    ideal_reply: Mapped[str] = mapped_column(Text, nullable=False)

    # Expected structured output the agent should produce (e.g. extracted
    # entities, routing tags, action items), stored as JSON for flexibility.
    expected_structured_output: Mapped[dict] = mapped_column(JSON, nullable=False)

    category: Mapped[str] = mapped_column(String(64), nullable=False, default="general")
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")

    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc)
    )

    results: Mapped[list["EvaluationResult"]] = relationship(
        back_populates="golden_example", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<GoldenExample {self.external_id} intent={self.correct_intent!r}>"


class EvaluationRun(Base):
    """One execution of the evaluation engine against the golden dataset."""

    __tablename__ = "evaluation_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    label: Mapped[str] = mapped_column(String(128), nullable=False)  # e.g. git SHA / CI run id
    agent_model: Mapped[str] = mapped_column(String(128), nullable=False)
    judge_model: Mapped[str] = mapped_column(String(128), nullable=False)

    started_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc)
    )
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    total_examples: Mapped[int] = mapped_column(Integer, default=0)

    # Aggregate metrics, populated once the run completes. Kept denormalized
    # on the run row so dashboard queries don't need to re-aggregate results
    # every page load; `metrics_calculator` recomputes on demand as well.
    overall_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    intent_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    average_llm_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    hallucination_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)

    gate_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    gate_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    results: Mapped[list["EvaluationResult"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<EvaluationRun {self.label} score={self.average_llm_score}>"


class EvaluationResult(Base):
    """The judged outcome of the agent's response to one golden example, in one run."""

    __tablename__ = "evaluation_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)

    run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), index=True)
    golden_example_id: Mapped[str] = mapped_column(
        ForeignKey("golden_examples.id"), index=True
    )

    agent_response: Mapped[str] = mapped_column(Text, nullable=False)
    agent_predicted_intent: Mapped[str] = mapped_column(String(128), nullable=False)
    agent_structured_output: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    intent_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)

    # LLM-as-a-Judge scores, 0-10 scale
    accuracy_score: Mapped[float] = mapped_column(Float, nullable=False)
    correctness_score: Mapped[float] = mapped_column(Float, nullable=False)
    helpfulness_score: Mapped[float] = mapped_column(Float, nullable=False)
    tone_score: Mapped[float] = mapped_column(Float, nullable=False)
    hallucination_detected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)

    judge_reasoning: Mapped[str] = mapped_column(Text, nullable=False, default="")
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)

    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc)
    )

    run: Mapped["EvaluationRun"] = relationship(back_populates="results")
    golden_example: Mapped["GoldenExample"] = relationship(back_populates="results")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<EvaluationResult run={self.run_id} score={self.overall_score}>"
