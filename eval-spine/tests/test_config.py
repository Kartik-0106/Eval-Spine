"""Unit tests for eval_spine.config.Settings."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from eval_spine.config import LLMProvider, Settings


def test_default_settings_are_valid() -> None:
    settings = Settings(anthropic_api_key="x", openai_api_key="y")
    assert settings.judge_provider == LLMProvider.anthropic
    assert 0 <= settings.min_average_score <= 10


def test_min_average_score_out_of_range_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(min_average_score=15)


def test_hallucination_rate_must_be_a_fraction() -> None:
    with pytest.raises(ValidationError):
        Settings(max_hallucination_rate=1.5)


def test_is_production_property() -> None:
    dev = Settings(app_env="development")
    prod = Settings(app_env="production")
    assert dev.is_production is False
    assert prod.is_production is True
