"""Main FastAPI application entrypoint (V3.8 - Product-Grade API)."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.api.routers.assessments import router as assessments_router
from app.api.routers.code import router as code_router
from app.api.routers.content import router as content_router
from app.api.routers.curriculum import router as curriculum_router
from app.api.routers.learner import router as learner_router
from app.api.routers.sessions import router as sessions_router
from app.api.routers.users import router as users_router
from app.config import get_settings
from app.db.session import check_db_health, init_db

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager initializing database tables on startup."""
    await init_db()
    yield


class HealthCheckResponse(BaseModel):
    """Health check response schema."""

    status: str
    version: str
    environment: str
    database: dict[str, Any] = Field(default_factory=dict)


class RootResponse(BaseModel):
    """Root endpoint response schema."""

    message: str = "Adaptive Learning Platform API"
    status: str = "online"
    version: str = "1.0.0"


app = FastAPI(
    title=settings.app_name,
    description="Adaptive Learning System API — AI-driven personalized computer science mastery engine",
    version=settings.app_version,
    lifespan=lifespan,
)

# CORS middleware enabling seamless Next.js frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(users_router, prefix="/api")
app.include_router(curriculum_router, prefix="/api")
app.include_router(content_router, prefix="/api")
app.include_router(sessions_router, prefix="/api")
app.include_router(assessments_router, prefix="/api")
app.include_router(learner_router, prefix="/api")
app.include_router(code_router, prefix="/api")


@app.get("/", response_model=RootResponse, tags=["System"])
async def root() -> RootResponse:
    """Root API status endpoint."""
    return RootResponse(
        message="Adaptive Learning Platform API",
        status="online",
        version=settings.app_version,
    )


@app.get("/health", response_model=HealthCheckResponse, tags=["System"])
@app.get("/api/health", response_model=HealthCheckResponse, tags=["System"])
async def health_check() -> HealthCheckResponse:
    """System health check endpoint."""
    db_health = await check_db_health()
    overall_status = "healthy" if db_health.get("status") == "healthy" else "degraded"
    return HealthCheckResponse(
        status=overall_status,
        version=settings.app_version,
        environment=settings.environment,
        database=db_health,
    )
