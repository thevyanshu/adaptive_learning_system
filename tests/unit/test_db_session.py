"""Unit tests for database session, engine creation, and health check."""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.db.session import check_db_health, create_engine_for_url


@pytest.mark.asyncio
async def test_db_session_execution(db_session: AsyncSession):
    """Test that async session can execute basic queries."""
    result = await db_session.execute(text("SELECT 1 AS num"))
    row = result.scalar_one()
    assert row == 1


@pytest.mark.asyncio
async def test_create_engine_for_sqlite():
    """Test creating SQLite async engine."""
    engine = create_engine_for_url("sqlite+aiosqlite:///:memory:")
    assert isinstance(engine, AsyncEngine)
    assert engine.dialect.name == "sqlite"
    await engine.dispose()


@pytest.mark.asyncio
async def test_db_health_check():
    """Test database health check returns healthy status."""
    health = await check_db_health()
    assert "status" in health
    assert "connected" in health
    assert "latency_ms" in health
    assert isinstance(health["latency_ms"], float)
