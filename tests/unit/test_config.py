from __future__ import annotations

from pathlib import Path

import pytest

from story2game.config import load_settings, read_yaml_layers


def test_default_yaml_is_loaded() -> None:
    settings = load_settings()
    assert settings.llm.provider == "anthropic"
    assert settings.llm.models["strong"] == "claude-opus-5-5"
    assert settings.pipeline.max_attempts == 3


def test_overlay_and_env_precedence(monkeypatch: pytest.MonkeyPatch) -> None:
    assert load_settings("config/offline.yaml").llm.provider == "replay"
    monkeypatch.setenv("S2G_LLM__PROVIDER", "anthropic")
    monkeypatch.setenv("S2G_PIPELINE__MAX_ATTEMPTS", "5")
    settings = load_settings("config/offline.yaml")
    assert settings.llm.provider == "anthropic"
    assert settings.pipeline.max_attempts == 5
    assert settings.llm.models["fast"] == "claude-haiku-5-5"  # untouched siblings survive


def test_explicit_overrides_win() -> None:
    assert load_settings("config/offline.yaml", llm={"provider": "x"}).llm.provider == "x"


def test_deep_merge(tmp_path: Path) -> None:
    a, b = tmp_path / "a.yaml", tmp_path / "b.yaml"
    a.write_text("x: {y: 1, z: 2}\nw: 1\n")
    b.write_text("x: {z: 3}\n")
    assert read_yaml_layers(a, b) == {"x": {"y": 1, "z": 3}, "w": 1}


def test_missing_overlay_fails_fast() -> None:
    with pytest.raises(FileNotFoundError):
        load_settings("config/nope.yaml")
