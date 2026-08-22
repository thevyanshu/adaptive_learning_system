"""FastAPI application entrypoint, supporting local development and Vercel serverless deployment."""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.config import settings
from app.db.session import check_db_health
from app.llm.schemas import HealthCheckResponse


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    """Application lifespan context manager for startup and shutdown hooks."""
    # Startup tasks
    yield
    # Shutdown tasks


app = FastAPI(
    title="Adaptive Learning Platform API",
    description="Intelligent, Adaptive Learning Platform powered by LangGraph, Groq, and PostgreSQL",
    version=__version__,
    docs_url="/api/docs" if settings.debug else None,
    redoc_url="/api/redoc" if settings.debug else None,
    openapi_url="/api/openapi.json" if settings.debug else None,
    lifespan=lifespan,
)

# CORS Middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthCheckResponse, tags=["Health"])
@app.get("/api/health", response_model=HealthCheckResponse, tags=["Health"])
async def health_check() -> dict[str, Any]:
    """Return application, database, and environment health information."""
    db_health = await check_db_health()
    overall_status = "healthy" if db_health.get("connected") else "degraded"

    return {
        "status": overall_status,
        "environment": settings.app_env,
        "database": db_health,
        "version": __version__,
    }


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    """Root landing endpoint."""
    return {
        "message": "Adaptive Learning Platform API",
        "version": __version__,
        "status": "online",
    }
