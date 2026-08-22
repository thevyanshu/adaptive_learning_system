"""Database engine creation, session factory, dependency injection, and health checks."""

import logging
import time
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from urllib.parse import parse_qs, urlencode, urlparse, urlunparse
from app.config import settings

logger = logging.getLogger(__name__)


def normalize_db_url(url: str) -> str:
    """Normalize PostgreSQL database URL specifically for asyncpg and Neon."""
    if not url:
        return url

    # 1. Replace driver protocol with asyncpg
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://") and not url.startswith("postgresql+asyncpg://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

    parsed = urlparse(url)
    if "postgresql" in parsed.scheme:
        query_params = parse_qs(parsed.query)

        # 2. Strip parameters unsupported by asyncpg
        query_params.pop("channel_binding", None)
        query_params.pop("sslmode", None)

        # 3. asyncpg accepts ssl=require
        query_params["ssl"] = ["require"]

        new_query = urlencode(query_params, doseq=True)
        url = urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            new_query,
            parsed.fragment,
        ))

    return url


def create_engine_for_url(db_url: str) -> AsyncEngine:
    """Create an AsyncEngine configured for PostgreSQL or SQLite."""
    normalized_url = normalize_db_url(db_url)
    is_sqlite = normalized_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}

    engine_kwargs = {
        "echo": settings.db_echo,
        "future": True,
        "connect_args": connect_args,
    }

    if not is_sqlite:
        engine_kwargs["pool_pre_ping"] = True
        engine_kwargs["pool_recycle"] = 300

    return create_async_engine(normalized_url, **engine_kwargs)


engine: AsyncEngine = create_engine_for_url(settings.database_url)

async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for yielding an asynchronous SQLAlchemy database session."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


get_db_session = get_db


async def init_db() -> None:
    """Initialize database tables and automatically seed foundational data if empty."""
    from app.db.base import Base

    try:
        async with engine.begin() as conn:
            await conn.run_sync(lambda sync_conn: Base.metadata.create_all(sync_conn, checkfirst=True))
    except Exception as exc:
        logger.info(f"Schema initialization handled: {exc}")

    # Check if database is empty and auto-seed course & questions
    try:
        from pathlib import Path
        from app.curriculum.service import CurriculumService
        from app.assessment.service import QuestionService
        from app.curriculum.repository import CourseRepository

        async with async_session_factory() as session:
            course_repo = CourseRepository(session)
            existing = await course_repo.list_all(active_only=False, limit=1)
            if not existing:
                logger.info("Empty database detected on startup. Auto-seeding foundational course & questions...")
                course_file = Path("data") / "courses" / "python.yaml"
                questions_file = Path("data") / "questions" / "python_questions.yaml"
                if course_file.exists():
                    curr_svc = CurriculumService(session)
                    await curr_svc.ingest_course_from_file(course_file)
                if questions_file.exists():
                    q_svc = QuestionService(session)
                    await q_svc.ingest_questions_from_file(questions_file)
                await session.commit()
                logger.info("Auto-seeding completed successfully.")
    except Exception as exc:
        logger.warning(f"Auto-seeding skipped or encountered non-fatal error: {exc}")


async def check_db_health() -> dict[str, str | float | bool]:
    """Perform a lightweight database health check query and return status and latency."""
    start_time = time.perf_counter()
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "status": "healthy",
            "connected": True,
            "latency_ms": latency_ms,
            "dialect": engine.dialect.name,
        }
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        logger.error(f"Database health check failed: {exc}")
        return {
            "status": "unhealthy",
            "connected": False,
            "latency_ms": latency_ms,
            "error": str(exc),
        }
