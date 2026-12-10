"""Claude via the official Anthropic SDK, with structured output.

Strategy per call:

1. Stream a request with ``output_format=<Pydantic model>`` so the reply is
   constrained to the schema and parsed by the SDK. Streaming avoids HTTP
   timeouts on long scene JSON.
2. If the API rejects the schema (structured outputs do not support every
   JSON-Schema feature), fall back to schema-in-prompt JSON and validate it
   locally, re-asking with the validation errors up to ``max_output_retries``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import anthropic
from anthropic.types.beta import BetaMessageParam
from pydantic import ValidationError

from story2game.config import LLMSettings
from story2game.llm.base import (
    LLM_PROVIDERS,
    LLMError,
    LLMOutputError,
    LLMProvider,
    LLMRefusalError,
    LLMRequest,
    T,
)
from story2game.log import get_logger

log = get_logger(__name__)

FALLBACK_BETA = "server-side-fallback-2026-07-01"
# Models that accept server-side refusal fallbacks.
FALLBACK_MODELS = frozenset(
    {
        "claude-opus-5-5",
        "claude-opus-5",
        "claude-sonnet-5-5",
        "claude-fable-5-2",
        "claude-fable-5-1",
    }
)
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


@LLM_PROVIDERS.register("anthropic")
class AnthropicProvider(LLMProvider):
    def __init__(self, settings: LLMSettings, client: anthropic.Anthropic | None = None) -> None:
        super().__init__(settings)
        self.client = client or anthropic.Anthropic(timeout=settings.timeout_s)
        self._schema_unsupported: set[str] = set()

    def generate(self, request: LLMRequest[T]) -> T:
        schema_name = request.schema.__name__
        if schema_name not in self._schema_unsupported:
            try:
                return self._structured(request)
            except anthropic.BadRequestError as exc:
                log.warning(
                    "structured_output_rejected",
                    key=request.key,
                    schema=schema_name,
                    error=exc.message,
                )
                self._schema_unsupported.add(schema_name)
        return self._prompted_json(request)

    # -- request helpers -------------------------------------------------------------

    def _base_kwargs(self, request: LLMRequest[Any]) -> dict[str, Any]:
        model = self.settings.models[request.role]
        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": self.settings.max_tokens,
            "system": request.system,
            "output_config": {"effort": self.settings.effort[request.role]},
            "metadata": {"user_id": "story2game-pipeline"},
        }
        if self.settings.fallbacks and model in FALLBACK_MODELS:
            kwargs["betas"] = [FALLBACK_BETA]
            kwargs["fallbacks"] = "default"
        return kwargs

    def _structured(self, request: LLMRequest[T]) -> T:
        messages: list[BetaMessageParam] = [{"role": "user", "content": request.prompt}]
        with (
            _translate_errors(request.key),
            self.client.beta.messages.stream(
                **self._base_kwargs(request), messages=messages, output_format=request.schema
            ) as stream,
        ):
            message = stream.get_final_message()
        self._check_stop(request, message.stop_reason, message.stop_details)
        self.usage.add(message.usage.input_tokens, message.usage.output_tokens)
        if message.parsed_output is None:
            raise LLMOutputError(f"{request.key}: no structured output returned")
        log.info(
            "llm_call",
            key=request.key,
            model=message.model,
            mode="structured",
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
        )
        return message.parsed_output

    def _prompted_json(self, request: LLMRequest[T]) -> T:
        schema = json.dumps(request.schema.model_json_schema(), separators=(",", ":"))
        kwargs = self._base_kwargs(request)
        kwargs["system"] = (
            f"{request.system}\n\nReply with a single JSON object that validates against this "
            f"JSON Schema. No prose, no code fences.\n{schema}"
        )
        messages: list[BetaMessageParam] = [{"role": "user", "content": request.prompt}]
        last_error = ""
        for attempt in range(self.settings.max_output_retries + 1):
            with (
                _translate_errors(request.key),
                self.client.beta.messages.stream(**kwargs, messages=messages) as stream,
            ):
                message = stream.get_final_message()
            self._check_stop(request, message.stop_reason, message.stop_details)
            self.usage.add(message.usage.input_tokens, message.usage.output_tokens)
            text = "".join(b.text for b in message.content if b.type == "text")
            try:
                result = request.schema.model_validate_json(_FENCE.sub("", text.strip()))
            except ValidationError as exc:
                last_error = str(exc)
                log.warning("llm_output_invalid", key=request.key, attempt=attempt + 1)
                messages = [
                    *messages,
                    {"role": "assistant", "content": message.content},
                    {
                        "role": "user",
                        "content": "That JSON failed validation:\n"
                        f"{last_error}\nReply with the corrected JSON object only.",
                    },
                ]
                continue
            log.info(
                "llm_call",
                key=request.key,
                model=message.model,
                mode="prompted_json",
                input_tokens=message.usage.input_tokens,
                output_tokens=message.usage.output_tokens,
            )
            return result
        raise LLMOutputError(f"{request.key}: output never matched the schema: {last_error}")

    @staticmethod
    def _check_stop(request: LLMRequest[Any], stop_reason: str | None, details: Any) -> None:
        if stop_reason == "refusal":
            category = getattr(details, "category", None)
            raise LLMRefusalError(f"{request.key}: model declined (category={category})")
        if stop_reason == "max_tokens":
            raise LLMOutputError(f"{request.key}: reply was cut off at max_tokens")


@contextmanager
def _translate_errors(key: str) -> Iterator[None]:
    """Map SDK errors to pipeline errors, most specific first. Bad requests propagate."""
    try:
        yield
    except anthropic.BadRequestError:
        raise
    except anthropic.AuthenticationError as exc:
        raise LLMError(
            "Anthropic credentials missing or invalid: run `ant auth login` "
            "or set ANTHROPIC_API_KEY"
        ) from exc
    except anthropic.RateLimitError as exc:
        raise LLMError(f"{key}: rate limited after SDK retries") from exc
    except anthropic.APIStatusError as exc:
        raise LLMError(f"{key}: API error {exc.status_code}: {exc.message}") from exc
    except anthropic.APIConnectionError as exc:
        raise LLMError(f"{key}: could not reach the Anthropic API") from exc
