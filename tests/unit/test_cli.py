from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from story2game.cli import app

runner = CliRunner()


def test_validate_example(example_dir: Path) -> None:
    result = runner.invoke(app, ["validate", str(example_dir / "game.json")])
    assert result.exit_code == 0, result.output
    assert "2,187" in result.output and "OK" in result.output


def test_validate_reports_errors_as_json(example_dir: Path, tmp_path: Path) -> None:
    game = json.loads((example_dir / "game.json").read_text())
    game["endings"][-1]["if"] = {"f": "paid"}
    bad = tmp_path / "game.json"
    bad.write_text(json.dumps(game))
    result = runner.invoke(app, ["validate", str(bad), "--json"])
    assert result.exit_code == 1
    codes = {e["code"] for e in json.loads(result.output)["errors"]}
    assert "ENDING_FALLBACK" in codes


def test_offline_build_and_export(example_dir: Path, tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "build",
            str(example_dir / "scripts"),
            "-c",
            "config/offline.yaml",
            "--out",
            str(tmp_path / "data"),
            "--export",
            str(tmp_path / "game"),
            "--build-id",
            "t1",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "['WITNESS']" in result.output
    assert (tmp_path / "game" / "game.json").is_file()
    assert (tmp_path / "game" / "assets" / "bg" / "mandap.svg").is_file()


def test_schema_command() -> None:
    result = runner.invoke(app, ["schema", "bible"])
    assert result.exit_code == 0
    assert json.loads(result.output)["title"] == "StoryBible"
