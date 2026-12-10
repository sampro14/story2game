"""Application settings loaded from layered YAML files and environment variables.

Precedence (highest first):

1. Keyword arguments passed to ``Settings(...)`` (tests).
2. Environment variables, ``S2G_<SECTION>__<KEY>``.
3. The overlay file named by ``S2G_CONFIG`` (or passed to :func:`load_settings`).
4. ``config/default.yaml``.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field
from pydantic.fields import FieldInfo
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict

ModelRole = Literal["strong", "fast"]
Effort = Literal["low", "medium", "high", "xhigh", "max"]


def _project_root() -> Path:
    """Repo root in a checkout; S2G_ROOT (or the working dir) when installed as a package."""
    if root := os.environ.get("S2G_ROOT"):
        return Path(root)
    source_root = Path(__file__).resolve().parents[2]
    return source_root if (source_root / "config").is_dir() else Path.cwd()


PROJECT_ROOT = _project_root()
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "default.yaml"
DEFAULT_MODELS: dict[ModelRole, str] = {"strong": "claude-opus-5-5", "fast": "claude-haiku-5-5"}
DEFAULT_EFFORT: dict[ModelRole, Effort] = {"strong": "high", "fast": "low"}


class AppSettings(BaseModel):
    name: str = "story2game"
    env: str = "development"
    log_level: str = "INFO"
    log_format: Literal["console", "json"] = "console"


class LLMSettings(BaseModel):
    provider: str = "anthropic"
    models: dict[ModelRole, str] = Field(default_factory=lambda: dict(DEFAULT_MODELS))
    effort: dict[ModelRole, Effort] = Field(default_factory=lambda: dict(DEFAULT_EFFORT))
    max_tokens: int = 32000
    timeout_s: float = 600
    max_output_retries: int = 2
    fallbacks: bool = True
    replay_dir: Path = Path("examples/pay-by-friday/fixtures")


class PipelineSettings(BaseModel):
    max_attempts: int = 3
    require_approval: bool = False
    min_scenes_per_episode: int = 2
    max_scenes_per_episode: int = 5
    choices_per_scene: int = 3
    fx_limit: int = 15
    judge: bool = True


class ValidationSettings(BaseModel):
    ending_share_min: float = 0.10
    ending_share_max: float = 0.60
    max_states: int = 250_000
    sample_routes: int = 4


class AssetSettings(BaseModel):
    image: str = "placeholder"
    audio: str = "placeholder"
    voice: str = "none"
    cache_dir: Path = Path(".cache/assets")


class StorageSettings(BaseModel):
    backend: str = "local"
    root: Path = Path("data")


class CheckpointerSettings(BaseModel):
    backend: str = "memory"
    sqlite_path: Path = Path("data/checkpoints.sqlite")


class APISettings(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])
    max_upload_mb: int = 2
    workers: int = 2
    runtime_dir: Path = Path("runtime")
    examples_dir: Path = Path("examples")


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def read_yaml_layers(*paths: Path) -> dict[str, Any]:
    """Read YAML files in order and deep-merge them (later files win)."""
    data: dict[str, Any] = {}
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f"config file not found: {path}")
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError(f"config file must contain a mapping: {path}")
        data = _deep_merge(data, loaded)
    return data


class _YamlLayersSource(PydanticBaseSettingsSource):
    """Settings source backed by the merged YAML layers."""

    layers: tuple[Path, ...] = ()

    def get_field_value(self, field: FieldInfo, field_name: str) -> tuple[Any, str, bool]:
        return None, field_name, False  # pragma: no cover - __call__ is used instead

    def __call__(self) -> dict[str, Any]:
        return read_yaml_layers(*self.layers)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="S2G_",
        env_nested_delimiter="__",
        env_file=".env",
        extra="ignore",
    )

    app: AppSettings = Field(default_factory=AppSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    pipeline: PipelineSettings = Field(default_factory=PipelineSettings)
    validation: ValidationSettings = Field(default_factory=ValidationSettings)
    assets: AssetSettings = Field(default_factory=AssetSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    checkpointer: CheckpointerSettings = Field(default_factory=CheckpointerSettings)
    api: APISettings = Field(default_factory=APISettings)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        yaml_source = _YamlLayersSource(settings_cls)
        yaml_source.layers = _ACTIVE_LAYERS
        return init_settings, env_settings, dotenv_settings, yaml_source


_ACTIVE_LAYERS: tuple[Path, ...] = ()


def config_layers(overlay: str | Path | None = None) -> tuple[Path, ...]:
    """Return the YAML files to load: the default plus an optional overlay."""
    layers: list[Path] = [DEFAULT_CONFIG] if DEFAULT_CONFIG.is_file() else []
    overlay = overlay or os.environ.get("S2G_CONFIG")
    if overlay:
        path = Path(overlay)
        if not path.is_absolute() and not path.exists():
            path = PROJECT_ROOT / path
        layers.append(path)
    return tuple(layers)


def load_settings(overlay: str | Path | None = None, **overrides: Any) -> Settings:
    """Build settings from YAML layers, the environment and explicit overrides."""
    global _ACTIVE_LAYERS
    _ACTIVE_LAYERS = config_layers(overlay)
    return Settings(**overrides)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Process-wide settings, loaded once."""
    return load_settings()
