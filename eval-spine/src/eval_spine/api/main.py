"""FastAPI application entrypoint: dashboard + JSON API for evaluation results."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from eval_spine.api.routes import dashboard, evaluations, health
from eval_spine.config import get_settings
from eval_spine.db.session import init_db
from eval_spine.logging_config import configure_logging, get_logger

logger = get_logger(__name__)


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()

    app = FastAPI(
        title="Eval Spine",
        description="Production-ready AI Evaluation Harness for customer support agents.",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )

    import os
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    os.makedirs(static_dir, exist_ok=True)
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    app.include_router(health.router)
    app.include_router(evaluations.router, prefix="/api/v1", tags=["evaluations"])
    app.include_router(dashboard.router, tags=["dashboard"])

    @app.on_event("startup")
    def on_startup() -> None:
        logger.info("Starting Eval Spine (env=%s)", settings.app_env.value)
        init_db()

    return app


app = create_app()
