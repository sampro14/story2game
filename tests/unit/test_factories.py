from __future__ import annotations

import pytest

from story2game.agents import AGENTS, AgentFactory
from story2game.agents.writers import JudgeAgent, SceneDesignerAgent
from story2game.assets import AssetGeneratorFactory
from story2game.config import AssetSettings, Settings, StorageSettings
from story2game.llm import LLMProviderFactory
from story2game.llm.anthropic_provider import AnthropicProvider
from story2game.llm.replay import ReplayProvider
from story2game.registry import Registry, UnknownComponentError
from story2game.storage import LocalStorage, MemoryStorage, StorageFactory


def test_registry_rejects_unknown_and_duplicates() -> None:
    reg: Registry[object] = Registry("thing")

    @reg.register("a")
    class A: ...

    assert reg.get("a") is A
    with pytest.raises(UnknownComponentError, match="available: a"):
        reg.get("b")
    with pytest.raises(ValueError):
        reg.register("a")(type("B", (), {}))


def test_llm_factory(offline_settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    assert set(LLMProviderFactory.available()) >= {"anthropic", "replay"}
    assert isinstance(LLMProviderFactory.create(offline_settings.llm), ReplayProvider)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    live = offline_settings.llm.model_copy(update={"provider": "anthropic"})
    assert isinstance(LLMProviderFactory.create(live), AnthropicProvider)
    with pytest.raises(UnknownComponentError):
        LLMProviderFactory.create(live.model_copy(update={"provider": "nope"}))


def test_agent_factory_builds_every_agent(offline_settings: Settings) -> None:
    agents = AgentFactory(offline_settings).build_all()
    assert isinstance(agents.design, SceneDesignerAgent)
    assert isinstance(agents.judge, JudgeAgent) and agents.judge.role == "fast"
    assert agents.design.llm is agents.recall.llm  # one shared provider
    assert set(AGENTS.names()) == {"ingest", "design", "recall", "direct", "art", "judge"}


def test_prompts_get_config_values(offline_settings: Settings) -> None:
    design = AgentFactory(offline_settings).build_all().design
    assert "-15 and +15" in design.system
    assert "$fx_limit" not in design.system


def test_storage_factory(tmp_path: object) -> None:
    assert isinstance(StorageFactory.create(StorageSettings(backend="memory")), MemoryStorage)
    assert isinstance(StorageFactory.create(StorageSettings(backend="local")), LocalStorage)


def test_asset_factory() -> None:
    gens = AssetGeneratorFactory.create(AssetSettings(image="placeholder", audio="none"))
    assert gens.image.extension == "svg"
    assert gens.audio.generate.__self__.__class__.__name__ == "NoAudio"  # type: ignore[attr-defined]
    with pytest.raises(UnknownComponentError):
        AssetGeneratorFactory.create(AssetSettings(image="dalle-9000"))
