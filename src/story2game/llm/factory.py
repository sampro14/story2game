"""Create the configured LLM provider by name."""

from __future__ import annotations

from story2game.config import LLMSettings

# Importing the implementations registers them.
from story2game.llm import anthropic_provider as _anthropic  # noqa: F401
from story2game.llm import replay as _replay  # noqa: F401
from story2game.llm.base import LLM_PROVIDERS, LLMProvider


class LLMProviderFactory:
    """``LLMProviderFactory.create(settings.llm)`` -> provider named by ``llm.provider``."""

    @staticmethod
    def create(settings: LLMSettings) -> LLMProvider:
        provider_cls = LLM_PROVIDERS.get(settings.provider)
        return provider_cls(settings)

    @staticmethod
    def available() -> list[str]:
        return LLM_PROVIDERS.names()
