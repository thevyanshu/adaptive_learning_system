"""Unit tests for application configuration and settings validation."""

from pydantic import SecretStr

from app.config import Settings


def test_settings_default_values():
    """Test that default configuration values are properly initialized."""
    settings = Settings(
        groq_api_key=SecretStr("test_key"),
        groq_model="openai/gpt-oss-120b",
        database_url="sqlite+aiosqlite:///:memory:",
    )

    assert settings.groq_model == "openai/gpt-oss-120b"
    assert settings.groq_api_key.get_secret_value() == "test_key"
    assert "sqlite" in settings.database_url
    assert settings.llm_timeout == 30.0
    assert settings.llm_max_retries == 3
    assert settings.langchain_tracing_v2 is False


def test_settings_secret_masking():
    """Test that secrets are masked in standard string representation."""
    settings = Settings(groq_api_key=SecretStr("super_secret_groq_key"))
    str_repr = str(settings)
    assert "super_secret_groq_key" not in str_repr
    assert "**********" in str_repr or "SecretStr" in str_repr


def test_settings_environment_override():
    """Test that environment variables override defaults."""
    custom_settings = Settings(
        groq_model="llama-3.3-70b-versatile",
        llm_timeout=15.0,
        app_env="production",
    )
    assert custom_settings.groq_model == "llama-3.3-70b-versatile"
    assert custom_settings.llm_timeout == 15.0
    assert custom_settings.app_env == "production"
