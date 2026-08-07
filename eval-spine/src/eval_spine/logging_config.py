"""
Logging configuration.

Provides a single `configure_logging()` entry point that sets up structured,
leveled logging for the whole application (API, engine, CLI, tests). Uses
`rich` for readable console output in development and falls back to plain
formatting elsewhere.
"""
from __future__ import annotations

import logging
import sys

from eval_spine.config import get_settings

_CONFIGURED = False


def configure_logging() -> None:
    """Idempotently configure root logging for the application."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    settings = get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)

    try:
        from rich.logging import RichHandler

        handler: logging.Handler = RichHandler(
            rich_tracebacks=True, show_time=True, show_path=False
        )
        fmt = "%(message)s"
    except ImportError:  # pragma: no cover - rich is a hard dependency but be defensive
        handler = logging.StreamHandler(sys.stdout)
        fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

    handler.setFormatter(logging.Formatter(fmt))

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(handler)

    # Quiet noisy third-party loggers unless we're in DEBUG mode.
    if level > logging.DEBUG:
        for noisy in ("httpx", "httpcore", "sqlalchemy.engine", "uvicorn.access"):
            logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Convenience accessor that guarantees logging is configured first."""
    configure_logging()
    return logging.getLogger(name)
