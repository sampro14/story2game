from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from story2game.config import Settings
from story2game.pipeline import BuildRunner
from story2game.schemas import Game
from story2game.storage import MemoryStorage

pytestmark = pytest.mark.integration


def scripts(example_dir: Path) -> list[str]:
    return [p.read_text() for p in sorted((example_dir / "scripts").glob("*.txt"))]


def runner(settings: Settings) -> tuple[BuildRunner, MemoryStorage]:
    storage = MemoryStorage()
    return BuildRunner(settings, storage=storage), storage


def test_replay_build_reproduces_the_reference_game(
    offline_settings: Settings, example_dir: Path, game: Game
) -> None:
    run, storage = runner(offline_settings)
    result = run.start("b1", scripts(example_dir))

    assert result.status == "done"
    built = Game.model_validate(storage.read_json("builds/b1/game.json"))
    assert built == game

    report = storage.read_json("builds/b1/report.json")
    assert report["ok"] is True
    assert report["simulation"]["paths"] == 2187
    assert len(report["judge"]) == 9
    manifest = storage.read_json("builds/b1/manifest.json")
    assert len(manifest["backgrounds"]) == 9
    assert storage.exists(f"builds/b1/{manifest['portraits'][0]['file']}")


def test_validator_catches_and_graph_fixes_the_witness_bug(
    offline_settings: Settings, example_dir: Path
) -> None:
    run, _ = runner(offline_settings)
    events: list[tuple[str, list[str]]] = []
    result = run.start(
        "b2",
        scripts(example_dir),
        on_event=lambda n, u: events.append((n, [e["code"] for e in u.get("errors", [])])),
    )

    assert result.nodes == [
        "ingest",
        "design",
        "recall",
        "direct",
        "validate",
        "recall",
        "direct",
        "validate",
        "judge",
        "art",
        "package",
    ]
    assert ("validate", ["WITNESS"]) in events
    assert result.values["attempts"] == {"design": 1, "recall": 2}


@pytest.fixture
def stubborn_settings(offline_settings: Settings, example_dir: Path, tmp_path: Path) -> Settings:
    """Fixtures where the recall writer never fixes the witness bug."""
    fixtures = tmp_path / "fixtures"
    shutil.copytree(example_dir / "fixtures", fixtures)
    shutil.copy(fixtures / "recall.e2s1@1.json", fixtures / "recall.e2s1.json")
    llm = offline_settings.llm.model_copy(update={"replay_dir": fixtures})
    return offline_settings.model_copy(update={"llm": llm})


def test_repeated_failure_goes_to_human_review(
    stubborn_settings: Settings, example_dir: Path
) -> None:
    run, storage = runner(stubborn_settings)
    result = run.start("b3", scripts(example_dir))

    assert result.status == "awaiting_review"
    assert result.values["attempts"]["recall"] == 3
    assert result.review is not None and result.review["errors"][0]["code"] == "WITNESS"
    assert not storage.exists("builds/b3/game.json")

    with pytest.raises(ValueError):
        run.resume("b1-unknown", approved=True)

    approved = run.resume("b3", approved=True, note="ship it, fix in v2")
    assert approved.status == "done"
    report = storage.read_json("builds/b3/report.json")
    assert report["review"] == {"approved": True, "note": "ship it, fix in v2"}
    assert report["ok"] is False


def test_rejected_review_ends_the_build(stubborn_settings: Settings, example_dir: Path) -> None:
    run, storage = runner(stubborn_settings)
    run.start("b4", scripts(example_dir))
    result = run.resume("b4", approved=False)
    assert result.status == "rejected"
    assert storage.list("builds/b4") == []


def test_require_approval_pauses_valid_builds(
    offline_settings: Settings, example_dir: Path
) -> None:
    pipeline = offline_settings.pipeline.model_copy(update={"require_approval": True})
    run, _ = runner(offline_settings.model_copy(update={"pipeline": pipeline}))
    assert run.start("b5", scripts(example_dir)).status == "awaiting_review"
    assert run.resume("b5", approved=True).status == "done"


def test_outputs_are_plain_json(offline_settings: Settings, example_dir: Path) -> None:
    run, storage = runner(offline_settings)
    run.start("b6", scripts(example_dir))
    for key in ("game", "manifest", "report", "story_bible"):
        json.loads(storage.read_bytes(f"builds/b6/{key}.json"))
