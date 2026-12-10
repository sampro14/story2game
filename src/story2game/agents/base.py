"""Agent base class, prompt loading and the agent registry."""

from __future__ import annotations

import json
from abc import ABC
from importlib import resources
from string import Template
from typing import Any, ClassVar

from pydantic import BaseModel

from story2game.config import ModelRole, Settings
from story2game.llm.base import LLMProvider, LLMRequest, T
from story2game.registry import Registry
from story2game.schemas.report import Issue


def load_prompt(name: str, **values: object) -> str:
    """Load ``prompts/<name>.md`` and substitute ``$placeholders`` from config."""
    text = resources.files("story2game.prompts").joinpath(f"{name}.md").read_text("utf-8")
    return Template(text).safe_substitute({k: str(v) for k, v in values.items()})


def _dump(value: Any) -> str:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json", by_alias=True, exclude_none=True)
    elif isinstance(value, list) and value and isinstance(value[0], BaseModel):
        value = [v.model_dump(mode="json", by_alias=True, exclude_none=True) for v in value]
    return json.dumps(value, ensure_ascii=False, indent=1)


class Agent(ABC):
    """One specialised model call bound to a schema.

    Subclasses set ``name`` (prompt file and task-key prefix) and ``role`` (which
    configured model to use) and implement a typed ``run`` method.
    """

    name: ClassVar[str]
    role: ClassVar[ModelRole] = "strong"

    def __init__(self, llm: LLMProvider, settings: Settings) -> None:
        self.llm = llm
        self.settings = settings
        p = settings.pipeline
        self.system = load_prompt(
            self.name,
            min_scenes=p.min_scenes_per_episode,
            max_scenes=p.max_scenes_per_episode,
            choices_per_scene=p.choices_per_scene,
            fx_limit=p.fx_limit,
        )

    def ask(
        self,
        key: str,
        schema: type[T],
        sections: dict[str, Any],
        *,
        task: str,
        attempt: int = 1,
        feedback: list[Issue] | None = None,
    ) -> T:
        """Render tagged input sections, add validator feedback, call the model."""
        parts = [f"<{tag}>\n{_dump(value)}\n</{tag}>" for tag, value in sections.items()]
        if feedback:
            errors = [i.model_dump(exclude_none=True) for i in feedback]
            parts.append(
                "<validator_errors>\nYour previous output failed these checks. Fix exactly "
                f"these and keep everything else the same.\n{_dump(errors)}\n</validator_errors>"
            )
        parts.append(task)
        request = LLMRequest(
            key=key,
            system=self.system,
            prompt="\n\n".join(parts),
            schema=schema,
            role=self.role,
            attempt=attempt,
        )
        return self.llm.generate(request)


AGENTS: Registry[Agent] = Registry("agent")
