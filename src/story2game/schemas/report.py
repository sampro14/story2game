"""Validation issues and the build report."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from story2game.schemas.agents import SceneScore
from story2game.schemas.common import Model

Owner = Literal["ingest", "design", "recall", "direct", "package"]
Severity = Literal["error", "warning"]


class Issue(Model):
    """A machine-readable problem, routed back to the agent that owns it."""

    owner: Owner
    code: str
    msg: str
    scene: str | None = None
    severity: Severity = "error"


class EndingStat(Model):
    id: str
    title: str
    paths: int
    share: float


class SampleRoute(Model):
    picks: list[str]
    ending: str
    recalls: int


class SimulationReport(Model):
    paths: int
    merged_states: int
    choice_scenes: int
    stuck_paths: int
    avg_recalls: float
    endings: list[EndingStat]
    sample_routes: list[SampleRoute] = Field(default_factory=list)


class ValidationReport(Model):
    ok: bool
    errors: list[Issue] = Field(default_factory=list)
    warnings: list[Issue] = Field(default_factory=list)
    simulation: SimulationReport | None = None
    judge: list[SceneScore] = Field(default_factory=list)
