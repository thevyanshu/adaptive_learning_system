"""Groq LLM client wrapper providing retry handling, timeouts, and structured output parsing."""

import logging
from typing import TypeVar

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from pydantic import BaseModel
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMClientError(Exception):
    """Base exception for LLM client failures."""

    pass


class LLMTimeoutError(LLMClientError):
    """Raised when an LLM call exceeds the configured timeout."""

    pass


class LLMStructuredOutputError(LLMClientError):
    """Raised when the LLM output cannot be parsed into the expected schema."""

    pass


class GroqLLMService:
    """Service wrapping LangChain's ChatGroq with retries, timeouts, and structured output."""

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        temperature: float = 0.2,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        self.api_key = api_key or settings.groq_api_key.get_secret_value()
        self.model_name = model_name or settings.groq_model
        self.temperature = temperature
        self.timeout = timeout if timeout is not None else settings.llm_timeout
        self.max_retries = max_retries if max_retries is not None else settings.llm_max_retries
        self._llm: ChatGroq | None = None

    @property
    def llm(self) -> ChatGroq:
        """Lazily initialize and return the ChatGroq instance."""
        if self._llm is None:
            if not self.api_key:
                logger.warning("GROQ_API_KEY is not set. Real LLM requests will fail.")
            self._llm = ChatGroq(
                groq_api_key=self.api_key or "placeholder_key",
                model_name=self.model_name,
                temperature=self.temperature,
                request_timeout=self.timeout,
            )
        return self._llm

    def _build_messages(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> list[BaseMessage]:
        """Build the list of LangChain messages from system and user prompts."""
        messages: list[BaseMessage] = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        return messages

    async def generate_text(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> str:
        """Generate plain text from Groq with retry logic and error handling."""
        messages = self._build_messages(prompt, system_prompt)

        @retry(
            reraise=True,
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            retry=retry_if_exception_type((Exception,)),
            before_sleep=before_sleep_log(logger, logging.WARNING),
        )
        async def _invoke() -> str:
            response = await self.llm.ainvoke(messages)
            if isinstance(response.content, str):
                return response.content
            return str(response.content)

        try:
            return await _invoke()
        except Exception as exc:
            logger.error(f"Groq LLM text generation failed after retries: {exc}")
            raise LLMClientError(f"LLM generation failed: {exc}") from exc

    async def generate_structured(
        self,
        prompt: str,
        schema: type[T] | None = None,
        system_prompt: str | None = None,
        response_model: type[T] | None = None,
    ) -> T:
        """Generate structured output validated against a Pydantic schema."""
        target_schema = schema or response_model
        if target_schema is None:
            raise ValueError("Either 'schema' or 'response_model' must be provided")

        messages = self._build_messages(prompt, system_prompt)
        structured_llm = self.llm.with_structured_output(target_schema)

        @retry(
            reraise=True,
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            retry=retry_if_exception_type((Exception,)),
            before_sleep=before_sleep_log(logger, logging.WARNING),
        )
        async def _invoke_structured() -> T:
            result = await structured_llm.ainvoke(messages)
            if isinstance(result, target_schema):
                return result
            if isinstance(result, dict):
                return target_schema.model_validate(result)
            raise LLMStructuredOutputError(
                f"Expected {target_schema.__name__} instance or dict, got {type(result)}"
            )

        try:
            return await _invoke_structured()
        except Exception as exc:
            logger.error(f"Groq LLM structured generation failed: {exc}")
            raise LLMStructuredOutputError(
                f"Failed to generate structured output for {target_schema.__name__}: {exc}"
            ) from exc


# Global singleton instance for application use
llm_service = GroqLLMService()

# Alias for terminology consistency
GroqLLMClient = GroqLLMService
llm_client = llm_service
