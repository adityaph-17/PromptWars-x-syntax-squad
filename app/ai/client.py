"""Provider-independent AI client primitives and Groq structured-output implementation."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar

import groq
from pydantic import BaseModel, ValidationError

from app.logging_config import redact_sensitive_text

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class AIError(Exception):
    """Base exception for AI integration failures."""

    error_category: str = "api_error"

    def __init__(
        self,
        message: str,
        *,
        user_message: str | None = None,
        raw_excerpt: str | None = None,
    ) -> None:
        safe_message = redact_sensitive_text(message)
        super().__init__(safe_message)
        self.user_message = redact_sensitive_text(user_message or safe_message)
        self.raw_excerpt = redact_sensitive_text(raw_excerpt) if raw_excerpt else None


class AIConfigurationError(AIError):
    """Raised when required AI provider configuration or API key slot is missing."""

    error_category = "api_error"


class AIAuthenticationError(AIError):
    """Raised when the AI provider rejects an API key or permission."""

    error_category = "auth_error"


class AITimeoutError(AIError):
    """Raised when the AI provider request times out."""

    error_category = "timeout"


class AIRateLimitError(AIError):
    """Raised when the AI provider enforces a rate limit."""

    error_category = "rate_limited"


class AIProviderError(AIError):
    """Raised on upstream AI provider errors."""

    error_category = "api_error"

    def __init__(
        self,
        message: str,
        *,
        user_message: str | None = None,
        retryable: bool = False,
        raw_excerpt: str | None = None,
    ) -> None:
        super().__init__(message, user_message=user_message, raw_excerpt=raw_excerpt)
        self.retryable = retryable


class AIValidationError(AIError):
    """Raised when AI output is malformed JSON or fails Pydantic schema validation."""

    error_category = "validation_error"


@dataclass(frozen=True)
class AIInvocationResult(Generic[SchemaT]):
    """Validated structured response and operational metrics from a single agent call."""

    parsed: SchemaT
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    model: str
    raw_excerpt: str
    attempts: int


def _truncate_excerpt(raw_text: str | None, limit: int = 1200) -> str:
    if not raw_text:
        return ""
    cleaned = redact_sensitive_text(str(raw_text)).strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit] + "...[truncated]"


def _enforce_strict_schema_node(node: Any) -> Any:
    """Recursively ensure every JSON Schema object node conforms to strict mode."""
    if isinstance(node, list):
        return [_enforce_strict_schema_node(item) for item in node]
    if not isinstance(node, dict):
        return node

    updated = {key: _enforce_strict_schema_node(val) for key, val in node.items()}

    # Strictly forbid additionalProperties and require every declared property for object schemas.
    if updated.get("type") == "object" or "properties" in updated:
        updated["type"] = "object"
        updated["additionalProperties"] = False
        props = updated.get("properties")
        if isinstance(props, dict):
            updated["required"] = list(props.keys())

    # Preserve clean $defs if present.
    if "$defs" in updated and isinstance(updated["$defs"], dict):
        updated["$defs"] = {
            name: _enforce_strict_schema_node(defn)
            for name, defn in updated["$defs"].items()
        }

    return updated


def build_strict_json_schema(schema_cls: type[BaseModel]) -> dict[str, Any]:
    """Generate a Groq-compatible strict JSON Schema dictionary from a Pydantic model."""
    return _enforce_strict_schema_node(schema_cls.model_json_schema())


def _extract_usage_counts(response: Any) -> tuple[int, int, int]:
    usage = getattr(response, "usage", None)
    if usage is None:
        return 0, 0, 0
    prompt_tokens = max(0, int(getattr(usage, "prompt_tokens", 0) or 0))
    completion_tokens = max(0, int(getattr(usage, "completion_tokens", 0) or 0))
    total_tokens = max(0, int(getattr(usage, "total_tokens", 0) or (prompt_tokens + completion_tokens)))
    return prompt_tokens, completion_tokens, total_tokens


def _extract_message_content(response: Any) -> str:
    choices = getattr(response, "choices", None)
    if not choices:
        raise AIValidationError(
            "AI provider returned no completion choices.",
            user_message="The AI agent returned an empty response.",
        )
    message = getattr(choices[0], "message", None)
    content = getattr(message, "content", None)
    if not isinstance(content, str) or not content.strip():
        raise AIValidationError(
            "AI provider returned an empty message payload.",
            user_message="The AI agent returned an incomplete response.",
        )
    return content.strip()


class GroqClient:
    """Shared, reusable Groq structured-output client supporting per-agent API keys."""

    def __init__(
        self,
        *,
        model: str,
        timeout: float = 45.0,
        max_retries: int = 2,
        retry_backoff_seconds: float = 0.75,
        client_factory: Callable[..., Any] | None = None,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        self.model = (model or "").strip()
        self.timeout = max(1.0, float(timeout))
        self.max_retries = max(0, int(max_retries))
        self.retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))
        self._client_factory = client_factory
        self._sleep = sleep_fn or time.sleep

    def _build_client(self, api_key: str) -> Any:
        # Handle transient retries explicitly in generate_structured rather than inside the SDK.
        factory = self._client_factory or groq.Groq
        return factory(
            api_key=api_key,
            timeout=self.timeout,
            max_retries=0,
        )

    def generate_structured(
        self,
        *,
        api_key: str,
        api_key_slot: str,
        schema_name: str,
        response_schema: type[SchemaT],
        system_prompt: str,
        user_payload: dict[str, Any],
        temperature: float = 0.2,
    ) -> AIInvocationResult[SchemaT]:
        """Call Groq chat completions with strict JSON Schema enforcement and validate via Pydantic."""
        normalized_key = (api_key or "").strip()
        if not normalized_key:
            raise AIConfigurationError(
                f"Missing required Groq API key for {api_key_slot}.",
                user_message=(
                    f"AI configuration is incomplete: {api_key_slot} is not configured on the server."
                ),
            )

        if not self.model:
            raise AIConfigurationError(
                "Missing required GROQ_MODEL configuration.",
                user_message="AI model configuration is missing on the server.",
            )

        strict_schema = build_strict_json_schema(response_schema)
        serialized_user_payload = json.dumps(user_payload, ensure_ascii=False)
        client = self._build_client(normalized_key)

        started_monotonic = time.monotonic()
        last_transient_error: AIError | None = None
        total_attempts = self.max_retries + 1

        for attempt in range(1, total_attempts + 1):
            try:
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": serialized_user_payload},
                    ],
                    temperature=temperature,
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": schema_name,
                            "strict": True,
                            "schema": strict_schema,
                        },
                    },
                )
            except (groq.AuthenticationError, groq.PermissionDeniedError) as exc:
                raise AIAuthenticationError(
                    f"Groq authentication failed for {api_key_slot}: {exc}",
                    user_message=(
                        f"AI provider authentication failed for {api_key_slot}. "
                        "Please verify the server API credentials."
                    ),
                ) from exc
            except groq.BadRequestError as exc:
                raise AIProviderError(
                    f"Groq rejected request payload for {schema_name}: {exc}",
                    user_message="The AI service rejected the planning request configuration.",
                    retryable=False,
                ) from exc
            except groq.APITimeoutError as exc:
                last_transient_error = AITimeoutError(
                    f"Groq request timed out on attempt {attempt} for {api_key_slot}: {exc}",
                    user_message="The AI planning service timed out. Please try again shortly.",
                )
            except groq.RateLimitError as exc:
                last_transient_error = AIRateLimitError(
                    f"Groq rate limit reached on attempt {attempt} for {api_key_slot}: {exc}",
                    user_message=(
                        "The AI planning service is temporarily rate-limited. "
                        "Please wait a moment and try again."
                    ),
                )
            except (groq.APIConnectionError, groq.InternalServerError) as exc:
                last_transient_error = AIProviderError(
                    f"Transient Groq service error on attempt {attempt}: {exc}",
                    user_message="The AI planning service is temporarily unavailable. Please retry.",
                    retryable=True,
                )
            except groq.APIStatusError as exc:
                status_code = getattr(exc, "status_code", 500)
                if status_code in (401, 403):
                    raise AIAuthenticationError(
                        f"Groq status {status_code} for {api_key_slot}: {exc}",
                        user_message=(
                            f"AI provider authentication failed for {api_key_slot}. "
                            "Please verify the server API credentials."
                        ),
                    ) from exc
                if status_code == 429:
                    last_transient_error = AIRateLimitError(
                        f"Groq HTTP 429 on attempt {attempt}: {exc}",
                        user_message=(
                            "The AI planning service is temporarily rate-limited. "
                            "Please wait a moment and try again."
                        ),
                    )
                elif status_code >= 500:
                    last_transient_error = AIProviderError(
                        f"Groq HTTP {status_code} on attempt {attempt}: {exc}",
                        user_message="The AI planning service encountered a temporary upstream error.",
                        retryable=True,
                    )
                else:
                    raise AIProviderError(
                        f"Groq HTTP {status_code} error: {exc}",
                        user_message="The AI planning service could not process the request.",
                        retryable=False,
                    ) from exc
            except groq.GroqError as exc:
                raise AIProviderError(
                    f"Unexpected Groq SDK error: {exc}",
                    user_message="The AI planning service failed to complete the request.",
                    retryable=False,
                ) from exc
            else:
                raw_content = _extract_message_content(response)
                excerpt = _truncate_excerpt(raw_content)

                try:
                    decoded = json.loads(raw_content)
                except json.JSONDecodeError as exc:
                    raise AIValidationError(
                        f"Malformed JSON from {schema_name}: {exc}",
                        user_message="The AI agent returned invalid JSON that failed validation.",
                        raw_excerpt=excerpt,
                    ) from exc

                try:
                    parsed = response_schema.model_validate(decoded)
                except ValidationError as exc:
                    raise AIValidationError(
                        f"Pydantic schema validation failed for {schema_name}: {exc}",
                        user_message=(
                            "The AI agent response missed required fields or violated schema constraints."
                        ),
                        raw_excerpt=excerpt,
                    ) from exc

                prompt_tokens, completion_tokens, total_tokens = _extract_usage_counts(response)
                latency_ms = max(0, int((time.monotonic() - started_monotonic) * 1000))

                return AIInvocationResult(
                    parsed=parsed,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    latency_ms=latency_ms,
                    model=self.model,
                    raw_excerpt=excerpt,
                    attempts=attempt,
                )

            if attempt < total_attempts and self.retry_backoff_seconds > 0:
                delay = min(self.retry_backoff_seconds * (2 ** (attempt - 1)), 4.0)
                self._sleep(delay)

        assert last_transient_error is not None
        raise last_transient_error
