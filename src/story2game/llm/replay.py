"""Replay provider: answers from recorded JSON fixtures instead of a model.

It makes the whole pipeline runnable offline, for free and deterministically:
CI uses it, and so does ``make demo``. A fixture is looked up as
``<key>@<attempt>.json`` first (to script a retry), then ``<key>.json``.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import ValidationError

from story2game.config import PROJECT_ROOT, LLMSettings
from story2game.llm.base import LLM_PROVIDERS, LLMError, LLMOutputError, LLMProvider, LLMRequest, T
from story2game.log import get_logger

log = get_logger(__name__)


class FixtureNotFoundError(LLMError):
    pass


@LLM_PROVIDERS.register("replay")
class ReplayProvider(LLMProvider):
    def __init__(self, settings: LLMSettings, fixtures_dir: Path | None = None) -> None:
        super().__init__(settings)
        directory = fixtures_dir or settings.replay_dir
        if not directory.is_absolute() and not directory.exists():
            directory = PROJECT_ROOT / directory
        self.dir = directory
        self.calls: list[str] = []

    def path_for(self, request: LLMRequest[T]) -> Path:
        for name in (f"{request.key}@{request.attempt}.json", f"{request.key}.json"):
            path = self.dir / name
            if path.is_file():
                return path
        raise FixtureNotFoundError(f"no replay fixture for '{request.key}' in {self.dir}")

    def generate(self, request: LLMRequest[T]) -> T:
        path = self.path_for(request)
        self.calls.append(path.name)
        self.usage.add(0, 0)
        log.info("llm_call", key=request.key, mode="replay", fixture=path.name)
        try:
            return request.schema.model_validate_json(path.read_text(encoding="utf-8"))
        except ValidationError as exc:
            raise LLMOutputError(
                f"fixture {path.name} does not match {request.schema.__name__}: {exc}"
            ) from exc
