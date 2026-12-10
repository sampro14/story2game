"""Validator entry points: schema parsing, hard checks and simulation."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from story2game.config import PipelineSettings, ValidationSettings
from story2game.schemas.bible import StoryBible
from story2game.schemas.game import Game
from story2game.schemas.report import Issue, Owner, ValidationReport
from story2game.validation.checks import CHECKS, CheckContext
from story2game.validation.simulator import simulate


def schema_issues(exc: ValidationError, scenes: list[dict[str, Any]] | None = None) -> list[Issue]:
    """Turn Pydantic errors into routed issues (scene errors go to the designer)."""
    issues: list[Issue] = []
    for err in exc.errors():
        loc = err["loc"]
        owner: Owner = "design"
        scene_id: str | None = None
        if len(loc) >= 2 and loc[0] == "scenes" and isinstance(loc[1], int) and scenes:
            scene_id = str(scenes[loc[1]].get("id", loc[1]))
            if "v" in loc:
                owner = "recall"
        where = ".".join(str(p) for p in loc)
        issues.append(
            Issue(owner=owner, code="SCHEMA", scene=scene_id, msg=f"{where}: {err['msg']}")
        )
    return issues


def parse_game(data: dict[str, Any]) -> tuple[Game | None, list[Issue]]:
    try:
        return Game.model_validate(data), []
    except ValidationError as exc:
        return None, schema_issues(exc, data.get("scenes"))


def validate_game(
    game: Game,
    bible: StoryBible | None = None,
    pipeline: PipelineSettings | None = None,
    validation: ValidationSettings | None = None,
) -> ValidationReport:
    """Run every hard check plus the path simulator."""
    ctx = CheckContext(game=game, bible=bible, settings=pipeline or PipelineSettings())
    issues: list[Issue] = [issue for check in CHECKS for issue in check(ctx)]
    simulation, sim_issues = simulate(game, validation or ValidationSettings())
    issues.extend(sim_issues)
    errors = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]
    return ValidationReport(ok=not errors, errors=errors, warnings=warnings, simulation=simulation)
