"""Application configuration and settings management using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Groq LLM Configuration
    groq_api_key: SecretStr = Field(
        default=SecretStr(""),
        description="API Key for Groq Cloud",
    )
    groq_model: str = Field(
        default="openai/gpt-oss-120b",
        description="Groq model identifier",
    )
    llm_timeout: float = Field(
        default=30.0,
        description="Timeout in seconds for LLM API calls",
    )
    llm_max_retries: int = Field(
        default=3,
        description="Maximum retry attempts for transient LLM errors",
    )

    # Database Configuration
    database_url: str = Field(
        default="sqlite+aiosqlite:///./adaptive_learning.db",
        description="Async SQLAlchemy database URL (PostgreSQL asyncpg or SQLite aiosqlite)",
    )
    db_echo: bool = Field(
        default=False,
        description="Enable SQLAlchemy query logging",
    )

    # LangSmith / Observability
    langchain_tracing_v2: bool = Field(
        default=False,
        description="Enable LangSmith tracing",
    )
    langchain_api_key: SecretStr = Field(
        default=SecretStr(""),
        description="API Key for LangSmith tracing",
    )
    langchain_project: str = Field(
        default="adaptive-learning",
        description="LangSmith project name",
    )

    # General Application Settings
    app_name: str = Field(
        default="Adaptive Learning Platform",
        description="Application title name",
    )
    app_version: str = Field(
        default="1.0.0",
        description="Application semantic version",
    )
    app_env: Literal["development", "testing", "staging", "production"] = Field(
        default="development",
        description="Current application execution environment",
    )
    debug: bool = Field(
        default=True,
        description="Debug mode toggle",
    )

    @property
    def environment(self) -> str:
        """Alias for app_env."""
        return self.app_env


@lru_cache
def get_settings() -> Settings:
    """Return a cached singleton instance of application settings."""
    return Settings()


settings = get_settings()
