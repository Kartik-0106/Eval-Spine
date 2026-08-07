"""Loads the golden dataset into the database (idempotent upsert by external_id)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from eval_spine.db.models import GoldenExample
from eval_spine.golden_dataset.seed_data import GOLDEN_DATASET
from eval_spine.logging_config import get_logger
from eval_spine.schemas.golden_dataset import GoldenExampleSchema

logger = get_logger(__name__)


def seed_golden_dataset(session: Session, dataset: list[GoldenExampleSchema] | None = None) -> int:
    """
    Insert (or update) golden dataset examples into the database.

    Returns the number of records inserted or updated.
    """
    dataset = dataset or GOLDEN_DATASET
    changed = 0

    for example in dataset:
        existing = session.scalar(
            select(GoldenExample).where(GoldenExample.external_id == example.external_id)
        )
        if existing:
            existing.customer_message = example.customer_message
            existing.correct_intent = example.correct_intent
            existing.ideal_reply = example.ideal_reply
            existing.expected_structured_output = example.expected_structured_output
            existing.category = example.category
            existing.difficulty = example.difficulty
        else:
            session.add(
                GoldenExample(
                    external_id=example.external_id,
                    customer_message=example.customer_message,
                    correct_intent=example.correct_intent,
                    ideal_reply=example.ideal_reply,
                    expected_structured_output=example.expected_structured_output,
                    category=example.category,
                    difficulty=example.difficulty,
                )
            )
        changed += 1

    session.flush()
    logger.info("Seeded %d golden dataset examples.", changed)
    return changed


def load_all_examples(session: Session) -> list[GoldenExample]:
    """Return every golden example currently in the database."""
    return list(session.scalars(select(GoldenExample).order_by(GoldenExample.external_id)))
