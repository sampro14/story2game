"""Provider-neutral interface the agents use to get structured output."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Generic, TypeVar

from pydantic import BaseModel

from story2game.config import LLMSettings, ModelRole
from story2game.registry import Registry

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    """The model call failed in a way a retry with the same input will not fix."""


class LLMOutputError(LLMError):
    """The model kept returning output that does not match the schema."""


class LLMRefusalError(LLMError):
    """The model declined the request."""


@dataclass(frozen=True)
class LLMRequest(Generic[T]):
    """One structured-output call.

    ``key`` is a stable task id (``design.ep1``, ``recall.e2s1``) used for logs,
    metrics and by the replay provider to find a recorded answer.
    """

    key: str
    system: str
    prompt: str
    schema: type[T]
    role: ModelRole = "strong"
    attempt: int = 1
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    def add(self, input_tokens: int, output_tokens: int) -> None:
        self.calls += 1
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens


class LLMProvider(ABC):
    """Returns a validated instance of ``request.schema``."""

    def __init__(self, settings: LLMSettings) -> None:
        self.settings = settings
        self.usage = Usage()

    @abstractmethod
    def generate(self, request: LLMRequest[T]) -> T: ...


LLM_PROVIDERS: Registry[LLMProvider] = Registry("llm provider")
