"""Command-line interface: validate, simulate, build, serve."""

from __future__ import annotations

import json
import os
import shutil
import sys
import uuid
from pathlib import Path
from typing import Annotated, Any

import typer

from story2game.config import load_settings
from story2game.log import configure_logging
from story2game.schemas import Game, StoryBible, ValidationReport

app = typer.Typer(
    help="Turn microdrama scripts into playable choice games.",
    no_args_is_help=True,
    add_completion=False,
)

ConfigOpt = Annotated[
    Path | None, typer.Option("--config", "-c", help="YAML overlay, e.g. config/offline.yaml")
]


def _settings(config: Path | None, **overrides: Any) -> Any:
    settings = load_settings(config, **overrides)
    configure_logging(settings.app)
    return settings


def _print_report(report: ValidationReport) -> None:
    sim = report.simulation
    if sim is not None:
        typer.echo(f"paths simulated   {sim.paths:,} ({sim.merged_states:,} distinct states)")
        typer.echo(f"choice scenes     {sim.choice_scenes}")
        typer.echo(f"stuck paths       {sim.stuck_paths}")
        typer.echo(f"avg recalls/path  {sim.avg_recalls}")
        typer.echo("endings:")
        for e in sim.endings:
            bar = "#" * round(e.share * 40)
            typer.echo(f"  {e.title:<22} {e.share:6.1%}  {e.paths:>6,}  {bar}")
    for issue in report.errors:
        typer.secho(
            f"ERROR   [{issue.owner}] {issue.code} {issue.scene or ''} {issue.msg}",
            fg=typer.colors.RED,
        )
    for issue in report.warnings:
        typer.secho(
            f"WARNING [{issue.owner}] {issue.code} {issue.scene or ''} {issue.msg}",
            fg=typer.colors.YELLOW,
        )
    typer.secho(
        "OK" if report.ok else "FAILED",
        bold=True,
        fg=typer.colors.GREEN if report.ok else typer.colors.RED,
    )


@app.command()
def validate(
    game_path: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="game.json")],
    bible: Annotated[
        Path | None, typer.Option(help="story_bible.json, enables spoiler checks")
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="print the report as JSON")] = False,
    config: ConfigOpt = None,
) -> None:
    """Run every hard check and the path simulator on a game. Exit 1 on errors."""
    from story2game.validation import validate_game

    settings = _settings(config)
    game = Game.model_validate_json(game_path.read_text())
    bible_path = bible or (game_path.parent / "story_bible.json")
    story = StoryBible.model_validate_json(bible_path.read_text()) if bible_path.exists() else None
    report = validate_game(game, story, settings.pipeline, settings.validation)
    if as_json:
        typer.echo(json.dumps(report.to_json_dict(), indent=1))
    else:
        _print_report(report)
    raise typer.Exit(0 if report.ok else 1)


@app.command()
def build(
    scripts: Annotated[list[Path], typer.Argument(help="script files, or one folder of .txt")],
    out: Annotated[Path, typer.Option(help="storage root for build outputs")] = Path("data"),
    export: Annotated[Path | None, typer.Option(help="copy the finished game here")] = None,
    approve: Annotated[bool, typer.Option(help="auto-approve if the build needs review")] = False,
    build_id: Annotated[str | None, typer.Option(help="defaults to a random id")] = None,
    config: ConfigOpt = None,
) -> None:
    """Run the full pipeline on episode scripts."""
    from story2game.pipeline import BuildRunner

    settings = _settings(config, storage={"backend": "local", "root": out})
    files = sorted(p for s in scripts for p in (sorted(s.glob("*.txt")) if s.is_dir() else [s]))
    if not files:
        raise typer.BadParameter("no script files found")
    runner = BuildRunner(settings)
    build_id = build_id or uuid.uuid4().hex[:12]
    typer.echo(f"build {build_id}: {len(files)} scripts, llm={settings.llm.provider}")

    def show(node: str, update: dict[str, Any]) -> None:
        codes = sorted({e["code"] for e in update.get("errors", [])})
        typer.echo(f"  {node:<13} {update.get('status', '')}" + (f"  {codes}" if codes else ""))

    result = runner.start(build_id, [p.read_text(encoding="utf-8") for p in files], show)
    if result.status == "awaiting_review":
        typer.secho("build needs human review:", fg=typer.colors.YELLOW)
        for err in (result.review or {}).get("errors", []):
            typer.echo(f"  [{err['owner']}] {err['code']} {err.get('scene') or ''} {err['msg']}")
        if not approve:
            typer.echo("re-run with --approve, or approve via the API")
            raise typer.Exit(2)
        result = runner.resume(build_id, approved=True, note="approved from CLI", on_event=show)
    if result.status != "done":
        typer.secho(f"build {build_id} ended as {result.status}", fg=typer.colors.RED)
        raise typer.Exit(1)

    prefix = out / "builds" / build_id
    typer.secho(f"done: {prefix}", fg=typer.colors.GREEN)
    if export is not None:
        export.mkdir(parents=True, exist_ok=True)
        for name in ("game.json", "manifest.json", "report.json"):
            shutil.copy(prefix / name, export / name)
        shutil.rmtree(export / "assets", ignore_errors=True)
        if (prefix / "assets").is_dir():
            shutil.copytree(prefix / "assets", export / "assets")
        typer.echo(f"exported to {export}")


@app.command()
def schema(
    name: Annotated[str, typer.Argument(help="game | bible | manifest")] = "game",
) -> None:
    """Print the JSON Schema of a data contract."""
    from story2game.schemas import AssetManifest

    models: dict[str, Any] = {"game": Game, "bible": StoryBible, "manifest": AssetManifest}
    if name not in models:
        raise typer.BadParameter(f"choose one of {', '.join(models)}")
    typer.echo(json.dumps(models[name].model_json_schema(by_alias=True), indent=1))


@app.command()
def serve(
    host: Annotated[str | None, typer.Option()] = None,
    port: Annotated[int | None, typer.Option()] = None,
    reload: Annotated[bool, typer.Option(help="auto-reload on code changes")] = False,
    config: ConfigOpt = None,
) -> None:
    """Run the API and the web runtime."""
    import uvicorn

    if config is not None:
        os.environ["S2G_CONFIG"] = str(config)  # read by create_app in the server process
    settings = _settings(config)
    uvicorn.run(
        "story2game.api.app:create_app",
        factory=True,
        reload=reload,
        host=host or settings.api.host,
        port=port or settings.api.port,
    )


if __name__ == "__main__":  # pragma: no cover
    sys.exit(app())
