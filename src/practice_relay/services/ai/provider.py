"""LLM provider abstraction. Services depend on `LLMProvider`, never on a vendor SDK."""

import logging
import time
from dataclasses import dataclass
from typing import Protocol, TypeVar

from pydantic import BaseModel

from practice_relay.config import Settings

log = logging.getLogger("practice_relay.ai")
T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Any failure: network, timeout, refusal, invalid output. Callers fall back to rules."""


@dataclass
class LLMResult[T]:
    output: T
    input_tokens: int
    output_tokens: int


class LLMProvider(Protocol):
    name: str
    model: str

    def parse(
        self, *, system: str, user: str, schema: type[T], max_tokens: int = 4000
    ) -> LLMResult[T]: ...


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str, model: str, effort: str, timeout: float):
        import anthropic

        self._anthropic = anthropic
        self.client = anthropic.Anthropic(api_key=api_key, timeout=timeout, max_retries=2)
        self.model = model
        self.effort = effort

    def parse(
        self, *, system: str, user: str, schema: type[T], max_tokens: int = 4000
    ) -> LLMResult[T]:
        try:
            resp = self.client.messages.parse(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_format=schema,
                output_config={"effort": self.effort},
            )
        except self._anthropic.APIError as e:  # connection, timeout, status errors
            raise LLMError(type(e).__name__) from e
        except Exception as e:  # schema validation of the reply
            raise LLMError(f"invalid output: {type(e).__name__}") from e
        if resp.stop_reason == "refusal":
            raise LLMError("refusal")
        if resp.stop_reason == "max_tokens" or resp.parsed_output is None:
            raise LLMError(f"incomplete output ({resp.stop_reason})")
        return LLMResult(resp.parsed_output, resp.usage.input_tokens, resp.usage.output_tokens)


def get_provider(settings: Settings) -> LLMProvider | None:
    if not settings.ai_enabled:
        return None
    return AnthropicProvider(
        settings.anthropic_api_key,
        settings.ai_model,
        settings.ai_effort,
        settings.ai_timeout_seconds,
    )


def call[T: BaseModel](
    provider: LLMProvider,
    purpose: str,
    account_id: str | None,
    *,
    system: str,
    user: str,
    schema: type[T],
    max_tokens: int = 4000,
) -> LLMResult[T]:
    """Call the provider and log one line of metadata. Never logs prompt or reply text."""
    start = time.perf_counter()
    try:
        result = provider.parse(system=system, user=user, schema=schema, max_tokens=max_tokens)
    except LLMError as e:
        log.warning(
            "ai_call purpose=%s account=%s model=%s duration_ms=%d outcome=fallback error=%s",
            purpose,
            account_id,
            provider.model,
            (time.perf_counter() - start) * 1000,
            e,
        )
        raise
    log.info(
        "ai_call purpose=%s account=%s model=%s duration_ms=%d outcome=ok "
        "input_tokens=%d output_tokens=%d",
        purpose,
        account_id,
        provider.model,
        (time.perf_counter() - start) * 1000,
        result.input_tokens,
        result.output_tokens,
    )
    return result
