"""A tiny named registry used by every factory in the project.

Implementations register themselves with a decorator and are then created by
name from configuration::

    LLM_PROVIDERS = Registry[LLMProvider]("llm provider")

    @LLM_PROVIDERS.register("anthropic")
    class AnthropicProvider(LLMProvider): ...

    provider_cls = LLM_PROVIDERS.get(settings.llm.provider)
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Generic, TypeVar

T = TypeVar("T")


class UnknownComponentError(LookupError):
    """Raised when configuration names an implementation that is not registered."""


class Registry(Generic[T]):
    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._items: dict[str, type[T]] = {}

    def register(self, name: str) -> Callable[[type[T]], type[T]]:
        def decorator(cls: type[T]) -> type[T]:
            if name in self._items and self._items[name] is not cls:
                raise ValueError(f"{self.kind} '{name}' is already registered")
            self._items[name] = cls
            return cls

        return decorator

    def get(self, name: str) -> type[T]:
        try:
            return self._items[name]
        except KeyError:
            known = ", ".join(sorted(self._items)) or "none"
            raise UnknownComponentError(
                f"unknown {self.kind} '{name}' (available: {known})"
            ) from None

    def names(self) -> list[str]:
        return sorted(self._items)

    def __contains__(self, name: object) -> bool:
        return name in self._items
