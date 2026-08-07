"""
Centralized configuration management.

All runtime configuration is loaded from environment variables (and an
optional .env file) via pydantic-settings. This is the single source of
truth for configuration — no module should read os.environ directly.
"""
from __future__ import annotations

from enum import Enum
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnv(str, Enum):
    development = "development"
    staging = "staging"
    production = "production"


class LLMProvider(str, Enum):
    anthropic = "anthropic"
    openai = "openai"


class Settings(BaseSettings):
    """Application settings, populated from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    app_env: AppEnv = AppEnv.development
    log_level: str = "INFO"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # --- Database ---
    database_url: str = Field(
        default="postgresql://eval_user:eval_password@localhost:5432/eval_spine"
    )
    db_pool_size: int = 5
    db_max_overflow: int = 10

    # --- LLM Judge ---
    judge_provider: LLMProvider = LLMProvider.anthropic
    judge_model: str = "claude-sonnet-4-6"
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # --- Agent under test ---
    agent_provider: LLMProvider = LLMProvider.anthropic
    agent_model: str = "claude-sonnet-4-6"

    # --- Deployment gate thresholds ---
    min_average_score: float = 8.0
    max_hallucination_rate: float = 0.05
    min_intent_accuracy: float = 0.85

    # --- Evaluation engine ---
    eval_concurrency: int = 5
    eval_run_label: str = "local"

    @field_validator("min_average_score")
    @classmethod
    def _validate_score_range(cls, v: float) -> float:
        if not 0 <= v <= 10:
            raise ValueError("min_average_score must be between 0 and 10")
        return v

    @field_validator("max_hallucination_rate", "min_intent_accuracy")
    @classmethod
    def _validate_fraction(cls, v: float) -> float:
        if not 0 <= v <= 1:
            raise ValueError("rate/accuracy fields must be a fraction between 0 and 1")
        return v

    @property
    def is_production(self) -> bool:
        return self.app_env == AppEnv.production


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (loaded once per process)."""
    return Settings()
