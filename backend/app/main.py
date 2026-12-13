"""FastAPI application entry point with lifespan, CORS, and centralized error handling."""

from __future__ import annotations

from contextlib import asynccontextmanager
import time
import uuid

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.api.router import api_v1_router
from app.core.config import get_settings
from app.core.database import check_database_connectivity, get_engine
from app.core.exceptions import AppError
from app.core.logging import configure_logging, get_logger
from app.schemas.common import ErrorResponse, SIMULATION_NOTICE

logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Application factory creating the configured FastAPI instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        logger.info(
            "Starting %s (%s) targeting %s",
            settings.app_name,
            settings.app_env,
            settings.safe_database_target,
        )
        try:
            db_info = check_database_connectivity(get_engine())
            logger.info("PostgreSQL connectivity verified: %s", db_info["status"])
        except Exception as exc:  # pragma: no cover - startup defensive guard
            logger.warning("Startup DB connectivity warning: %s", type(exc).__name__)
        yield
        get_engine().dispose()
        logger.info("Shutdown complete; database pool disposed.")

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            f"{SIMULATION_NOTICE}\n\n"
            "REST API v1 for Chhatrapati Sambhajinagar fictional facility discovery, "
            "synthetic resource simulation, deterministic request matching, and audit logging."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = req_id
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        response.headers["X-Request-ID"] = req_id
        logger.info(
            "method=%s path=%s status=%s duration_ms=%s request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
            req_id,
        )
        return response

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        payload = ErrorResponse(
            error=exc.error,
            detail=exc.message,
            code=exc.code,
            request_id=getattr(request.state, "request_id", None),
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = [
            f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        ]
        payload = ErrorResponse(
            error="request_validation_error",
            detail="; ".join(errors),
            code="VALIDATION_ERROR",
            request_id=getattr(request.state, "request_id", None),
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=payload.model_dump(),
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("Database integrity constraint violated: %s", type(exc).__name__)
        payload = ErrorResponse(
            error="database_constraint_violation",
            detail="The requested change violates a database integrity or capacity constraint.",
            code="INTEGRITY_ERROR",
            request_id=getattr(request.state, "request_id", None),
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=payload.model_dump(),
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("Database operational error: %s", type(exc).__name__)
        payload = ErrorResponse(
            error="database_error",
            detail="A database error occurred while processing the request.",
            code="DATABASE_ERROR",
            request_id=getattr(request.state, "request_id", None),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=payload.model_dump(),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application error: %s", type(exc).__name__)
        payload = ErrorResponse(
            error="internal_server_error",
            detail="An unexpected internal error occurred.",
            code="INTERNAL_ERROR",
            request_id=getattr(request.state, "request_id", None),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=payload.model_dump(),
        )

    app.include_router(api_v1_router)
    return app


app = create_app()
