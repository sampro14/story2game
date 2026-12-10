from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from story2game.config import Settings, load_settings
from story2game.schemas import Game, StoryBible

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "pay-by-friday"


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests never see the developer's S2G_* variables or .env file."""
    import os

    for key in [k for k in os.environ if k.startswith("S2G_")]:
        monkeypatch.delenv(key)
    monkeypatch.setitem(Settings.model_config, "env_file", None)


@pytest.fixture(scope="session")
def example_dir() -> Path:
    return EXAMPLE


@pytest.fixture
def game_data() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((EXAMPLE / "game.json").read_text())
    return data


@pytest.fixture
def game(game_data: dict[str, Any]) -> Game:
    return Game.model_validate(game_data)


@pytest.fixture
def bible() -> StoryBible:
    return StoryBible.model_validate_json((EXAMPLE / "story_bible.json").read_text())


@pytest.fixture
def offline_settings(tmp_path: Path) -> Settings:
    """Replay provider, in-memory checkpointer, storage under tmp_path."""
    return load_settings(
        "config/offline.yaml",
        storage={"backend": "local", "root": tmp_path / "data"},
        assets={
            "image": "placeholder",
            "audio": "placeholder",
            "voice": "none",
            "cache_dir": tmp_path / "cache",
        },
        checkpointer={"backend": "memory"},
    )
