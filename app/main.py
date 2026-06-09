"""app/main.py — FastAPI app factory with full error visibility."""
from __future__ import annotations

import logging
import time
import traceback
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.auth.router import router as auth_router
from app.api.v1.chat.router import router as chat_router
from app.api.v1.documents.router import router as documents_router
from app.core.config import settings
from app.core.logging_config import setup_logging
from app.db.database import check_database_connection

setup_logging(level=settings.LOG_LEVEL, fmt=settings.LOG_FORMAT, log_file=settings.LOG_FILE)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Starting up", extra={"app": settings.APP_NAME})
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)
    settings.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    await check_database_connection()

    try:
        from app.services.embedding import get_embedding_service
        get_embedding_service()
        logger.info("Embedding model ready")
    except Exception as exc:
        logger.warning("Embedding pre-warm failed", extra={"error": str(exc)})

    logger.info("Application ready")
    yield
    logger.info("Shutting down")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def timing_middleware(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        ms = (time.perf_counter() - start) * 1000
        response.headers["X-Process-Time-Ms"] = f"{ms:.1f}"
        return response

    # ── ALWAYS show real error in detail + full traceback in logs ────────
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        tb = traceback.format_exc()
        logger.error(
            "Unhandled exception: %s: %s\n%s",
            type(exc).__name__, str(exc), tb,
            extra={"path": request.url.path},
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": str(exc),          # Real error — not generic message
                "type": type(exc).__name__,
                "path": str(request.url.path),
            },
        )

    app.include_router(auth_router,      prefix=settings.API_PREFIX)
    app.include_router(documents_router, prefix=settings.API_PREFIX)
    app.include_router(chat_router,      prefix=settings.API_PREFIX)

    @app.get("/health", tags=["System"])
    async def health():
        db_ok = await check_database_connection()
        return {
            "status": "healthy" if db_ok else "degraded",
            "version": settings.APP_VERSION,
            "database": "connected" if db_ok else "unreachable",
            "environment": settings.ENVIRONMENT,
        }

    @app.get("/", include_in_schema=False)
    async def root():
        return {"message": f"Welcome to {settings.APP_NAME}", "docs": "/docs"}

    return app


app = create_app()
