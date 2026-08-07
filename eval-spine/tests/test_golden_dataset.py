"""Unit tests for eval_spine.golden_dataset."""
from __future__ import annotations

from eval_spine.golden_dataset.loader import load_all_examples, seed_golden_dataset
from eval_spine.golden_dataset.seed_data import GOLDEN_DATASET
from eval_spine.schemas.golden_dataset import GoldenExampleSchema


def test_seed_dataset_has_at_least_30_examples() -> None:
    assert len(GOLDEN_DATASET) >= 30


def test_all_examples_have_unique_external_ids() -> None:
    ids = [e.external_id for e in GOLDEN_DATASET]
    assert len(ids) == len(set(ids))


def test_all_examples_have_required_fields() -> None:
    for example in GOLDEN_DATASET:
        assert example.customer_message.strip()
        assert example.correct_intent.strip()
        assert example.ideal_reply.strip()
        assert isinstance(example.expected_structured_output, dict)
        assert example.expected_structured_output  # non-empty


def test_seeding_is_idempotent(db_session) -> None:  # noqa: ANN001
    first_count = seed_golden_dataset(db_session, GOLDEN_DATASET[:5])
    second_count = seed_golden_dataset(db_session, GOLDEN_DATASET[:5])
    assert first_count == 5
    assert second_count == 5

    examples = load_all_examples(db_session)
    assert len(examples) == 5  # no duplicates created on re-seed


def test_seeding_updates_existing_record(db_session) -> None:  # noqa: ANN001
    original = GOLDEN_DATASET[0]
    seed_golden_dataset(db_session, [original])

    updated = original.model_copy(update={"ideal_reply": "A brand new ideal reply."})
    seed_golden_dataset(db_session, [updated])

    examples = load_all_examples(db_session)
    assert len(examples) == 1
    assert examples[0].ideal_reply == "A brand new ideal reply."


def test_schema_rejects_empty_customer_message() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        GoldenExampleSchema(
            external_id="X",
            customer_message="",
            correct_intent="billing",
            ideal_reply="reply",
        )
