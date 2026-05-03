"""FastAPI application factory."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import ai, analytics, health, invoices, vendors
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.init_db import init_db

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    # In production prefer Alembic; init_db() is a safe no-op if tables exist.
    if os.getenv("AUTO_CREATE_TABLES", "1") == "1":
        try:
            init_db()
        except Exception as e:  # pragma: no cover
            logger.warning("init_db failed (continuing): %s", e)
    logger.info("Started %s v%s in %s mode", settings.APP_NAME, settings.APP_VERSION, settings.ENVIRONMENT)
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-powered invoice extraction & analytics REST API.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    # Routers
    app.include_router(health.router, prefix="", tags=["health"])
    app.include_router(invoices.router, prefix="/api/invoices", tags=["invoices"])
    app.include_router(vendors.router, prefix="/api/vendors", tags=["vendors"])
    app.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"])
    app.include_router(ai.router, prefix="/api/ai", tags=["ai"])

    return app


app = create_app()
