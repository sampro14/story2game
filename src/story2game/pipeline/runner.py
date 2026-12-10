"""Run, observe and resume builds. Shared by the CLI and the API worker."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.types import Command

from story2game.agents import AgentFactory
from story2game.assets import AssetService
from story2game.config import Settings
from story2game.llm import LLMProvider, LLMProviderFactory
from story2game.log import get_logger
from story2game.pipeline.graph import build_graph, create_checkpointer
from story2game.pipeline.nodes import PipelineContext
from story2game.storage import Storage, StorageFactory

log = get_logger(__name__)

EventHandler = Callable[[str, dict[str, Any]], None]


@dataclass
class RunResult:
    build_id: str
    status: str
    values: dict[str, Any]
    review: dict[str, Any] | None = None
    nodes: list[str] = field(default_factory=list)


class BuildRunner:
    def __init__(
        self,
        settings: Settings,
        *,
        storage: Storage | None = None,
        checkpointer: BaseCheckpointSaver[Any] | None = None,
        llm_factory: Callable[[], LLMProvider] | None = None,
    ) -> None:
        self.settings = settings
        self.storage = storage or StorageFactory.create(settings.storage)
        self.checkpointer = checkpointer or create_checkpointer(settings.checkpointer)
        self.llm_factory = llm_factory or (lambda: LLMProviderFactory.create(settings.llm))
        self.assets = AssetService.from_settings(settings.assets, self.storage)

    def _graph(self) -> Any:
        """A fresh graph per run (own LLM usage counters), sharing the checkpointer."""
        agents = AgentFactory(self.settings, self.llm_factory()).build_all()
        ctx = PipelineContext(self.settings, agents, self.storage, self.assets)
        return build_graph(ctx, self.checkpointer)

    @staticmethod
    def _config(build_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": build_id}, "recursion_limit": 60}

    def start(
        self, build_id: str, scripts: list[str], on_event: EventHandler | None = None
    ) -> RunResult:
        payload = {"build_id": build_id, "scripts": scripts, "attempts": {}, "status": "ingesting"}
        return self._drive(build_id, payload, on_event)

    def resume(
        self, build_id: str, approved: bool, note: str = "", on_event: EventHandler | None = None
    ) -> RunResult:
        if self.snapshot(build_id).get("status") != "awaiting_review":
            raise ValueError(f"build {build_id} is not waiting for review")
        command: Command[Any] = Command(resume={"approved": approved, "note": note})
        return self._drive(build_id, command, on_event)

    def _drive(self, build_id: str, payload: Any, on_event: EventHandler | None) -> RunResult:
        graph = self._graph()
        config = self._config(build_id)
        nodes: list[str] = []
        review: dict[str, Any] | None = None
        for chunk in graph.stream(payload, config, stream_mode="updates"):
            for node, update in chunk.items():
                if node == "__interrupt__":
                    review = update[0].value
                    continue
                nodes.append(node)
                log.debug("node_done", build_id=build_id, node=node)
                if on_event is not None:
                    on_event(node, update or {})
        snap = self.snapshot(build_id, graph)
        return RunResult(build_id, snap["status"], snap["values"], review, nodes)

    def snapshot(self, build_id: str, graph: Any | None = None) -> dict[str, Any]:
        """Current status, next node and values, read from the checkpointer."""
        state = (graph or self._graph()).get_state(self._config(build_id))
        values: dict[str, Any] = dict(state.values or {})
        waiting = "human_review" in (state.next or ())
        status = "awaiting_review" if waiting else values.get("status", "unknown")
        return {"status": status, "next": list(state.next or ()), "values": values}
