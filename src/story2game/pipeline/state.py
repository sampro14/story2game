"""Graph state. Plain JSON-able values only, so any checkpointer can persist it."""

from __future__ import annotations

from typing import Any, TypedDict


class Pending(TypedDict, total=False):
    design: list[int]  # episode numbers to (re)design
    recall: list[str]  # scene ids to (re)write variants for
    direct: list[str]  # scene ids to (re)direct


class BuildState(TypedDict, total=False):
    build_id: str
    scripts: list[str]
    bible: dict[str, Any] | None
    scenes: list[dict[str, Any]]
    endings: list[dict[str, Any]]
    errors: list[dict[str, Any]]
    warnings: list[dict[str, Any]]
    attempts: dict[str, int]
    pending: Pending
    report: dict[str, Any] | None
    judge: list[dict[str, Any]]
    manifest: dict[str, Any] | None
    outputs: dict[str, str]
    status: str
    review: dict[str, Any] | None
