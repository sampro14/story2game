"""Build agents from configuration, sharing one LLM provider."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeVar

from story2game.agents import writers as _writers  # noqa: F401 - registers the agents
from story2game.agents.base import AGENTS, Agent
from story2game.agents.writers import (
    ArtDirectorAgent,
    DirectorAgent,
    IngestAgent,
    JudgeAgent,
    RecallWriterAgent,
    SceneDesignerAgent,
)
from story2game.config import Settings
from story2game.llm import LLMProvider, LLMProviderFactory

A = TypeVar("A", bound=Agent)


@dataclass(frozen=True)
class AgentSet:
    ingest: IngestAgent
    design: SceneDesignerAgent
    recall: RecallWriterAgent
    direct: DirectorAgent
    art: ArtDirectorAgent
    judge: JudgeAgent


class AgentFactory:
    def __init__(self, settings: Settings, llm: LLMProvider | None = None) -> None:
        self.settings = settings
        self.llm = llm or LLMProviderFactory.create(settings.llm)

    def create(self, name: str) -> Agent:
        return AGENTS.get(name)(self.llm, self.settings)

    def _typed(self, name: str, cls: type[A]) -> A:
        agent = self.create(name)
        if not isinstance(agent, cls):
            raise TypeError(f"agent '{name}' is {type(agent).__name__}, expected {cls.__name__}")
        return agent

    def build_all(self) -> AgentSet:
        return AgentSet(
            ingest=self._typed("ingest", IngestAgent),
            design=self._typed("design", SceneDesignerAgent),
            recall=self._typed("recall", RecallWriterAgent),
            direct=self._typed("direct", DirectorAgent),
            art=self._typed("art", ArtDirectorAgent),
            judge=self._typed("judge", JudgeAgent),
        )
