"""HireLoop API application factory."""

from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.routes import (
    analytics,
    appeals,
    auth,
    billing,
    health,
    integrations,
    interviews,
    jobs,
    meet,
    org,
    passport,
    privacy,
    recruiter,
    recruiter_media,
)
from app.api.routes import (
    settings as settings_routes,
)
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.base import create_all

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings = get_settings()

    # Apply any API keys saved from the Settings UI on top of the env config.
    try:
        from app.services.runtime_config import load_overrides

        load_overrides()
    except Exception:  # pragma: no cover - non-fatal
        logger.exception("could not load runtime settings overrides")

    # Refuse to boot a production environment with the insecure default secret.
    if settings.is_production and settings.uses_default_secret:
        raise RuntimeError(
            "HIRELOOP_SECRET_KEY must be set to a strong value in production."
        )

    # Dev convenience; production runs Alembic migrations instead.
    if settings.auto_create_tables:
        await create_all()
    logger.info("HireLoop API started (env=%s)", settings.environment)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="HireLoop API",
        version=__version__,
        description="Validated, compliance-native AI hiring loop.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            elapsed = (time.perf_counter() - start) * 1000
            logger.exception(
                "request.error id=%s %s %s (%.1fms)",
                request_id,
                request.method,
                request.url.path,
                elapsed,
            )
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error", "request_id": request_id},
                headers={"X-Request-ID": request_id},
            )
        elapsed = (time.perf_counter() - start) * 1000
        logger.info(
            "request id=%s %s %s -> %s (%.1fms)",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            elapsed,
        )
        response.headers["X-Request-ID"] = request_id
        return response

    api_prefix = "/api"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(meet.router, prefix=api_prefix)
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(org.router, prefix=api_prefix)
    app.include_router(billing.router, prefix=api_prefix)
    app.include_router(integrations.router, prefix=api_prefix)
    app.include_router(analytics.router, prefix=api_prefix)
    app.include_router(privacy.router, prefix=api_prefix)
    app.include_router(recruiter.router, prefix=api_prefix)
    app.include_router(recruiter_media.router, prefix=api_prefix)
    app.include_router(settings_routes.router, prefix=api_prefix)
    app.include_router(jobs.router, prefix=api_prefix)
    app.include_router(interviews.router, prefix=api_prefix)
    app.include_router(appeals.router, prefix=api_prefix)
    app.include_router(passport.router, prefix=api_prefix)

    @app.get("/", tags=["meta"])
    async def root() -> dict[str, str]:
        return {"name": "HireLoop API", "version": __version__, "docs": "/docs"}

    return app


app = create_app()
