"""LangGraph wiring: agents in sequence, validator in the loop, human review on failure.

ingest -> design -> recall -> direct -> validate
             ^        ^                    |
             |        +---- recall errors -+
             +------------- design errors -+
                                           +-- too many attempts --> human_review
                                           +-- ok --> judge --> art --> package
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph

from story2game.config import CheckpointerSettings
from story2game.pipeline.nodes import PipelineContext, make_nodes
from story2game.pipeline.state import BuildState
from story2game.registry import UnknownComponentError


def route_after_validate(state: BuildState, max_attempts: int) -> str:
    errors = state.get("errors", [])
    if not errors:
        return "judge"
    owners = {e["owner"] for e in errors}
    owner = "design" if "design" in owners else "recall" if "recall" in owners else None
    if owner is None or state.get("attempts", {}).get(owner, 0) >= max_attempts:
        return "human_review"
    return owner


def build_graph(ctx: PipelineContext, checkpointer: BaseCheckpointSaver[Any] | None = None) -> Any:
    nodes = make_nodes(ctx)
    max_attempts = ctx.settings.pipeline.max_attempts
    require_approval = ctx.settings.pipeline.require_approval

    g: StateGraph[BuildState] = StateGraph(BuildState)
    for name, fn in nodes.items():
        if name == "human_review":
            g.add_node(name, fn, destinations=("art", END))
        else:
            g.add_node(name, fn)

    g.set_entry_point("ingest")
    g.add_edge("ingest", "design")
    g.add_edge("design", "recall")
    g.add_edge("recall", "direct")
    g.add_edge("direct", "validate")
    g.add_conditional_edges(
        "validate",
        lambda s: route_after_validate(s, max_attempts),
        {"judge": "judge", "design": "design", "recall": "recall", "human_review": "human_review"},
    )
    g.add_conditional_edges(
        "judge",
        lambda s: "human_review" if require_approval else "art",
        {"human_review": "human_review", "art": "art"},
    )
    g.add_edge("art", "package")
    g.add_edge("package", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())


def create_checkpointer(settings: CheckpointerSettings) -> BaseCheckpointSaver[Any]:
    """Factory: ``memory`` for tests and dev, ``sqlite`` to resume builds after a restart."""
    if settings.backend == "memory":
        return InMemorySaver()
    if settings.backend == "sqlite":
        try:
            from langgraph.checkpoint.sqlite import SqliteSaver
        except ImportError as exc:  # pragma: no cover - optional extra
            raise UnknownComponentError(
                "sqlite checkpointer needs the 'sqlite' extra: uv sync --extra sqlite"
            ) from exc
        path = Path(settings.sqlite_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        saver = SqliteSaver(sqlite3.connect(path, check_same_thread=False))
        saver.setup()
        return saver
    raise UnknownComponentError(f"unknown checkpointer '{settings.backend}' (memory, sqlite)")
