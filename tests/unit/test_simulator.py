from __future__ import annotations

from typing import Any

from story2game.config import ValidationSettings
from story2game.schemas import Game
from story2game.validation import simulate


def test_reference_game_numbers(game: Game) -> None:
    report, issues = simulate(game, ValidationSettings())
    assert report.paths == 3**7 == 2187
    assert report.choice_scenes == 7
    assert report.stuck_paths == 0
    assert all(e.paths > 0 for e in report.endings)
    assert sum(e.paths for e in report.endings) == report.paths
    assert all(0.10 <= e.share <= 0.60 for e in report.endings)
    assert report.avg_recalls > 3
    assert issues == []


def test_every_ending_has_a_sample_route(game: Game) -> None:
    report, _ = simulate(game, ValidationSettings())
    assert {r.ending for r in report.sample_routes} == {"truth", "silent", "broken"}
    assert all(len(r.picks) == 7 for r in report.sample_routes)


def test_unbacked_recall_is_detected(game_data: dict[str, Any]) -> None:
    # 'plan_expose' is also set by Arjun's scene, so it does not guarantee m_trap exists.
    variant = game_data["scenes"][8]["beats"][2]["v"][1]
    variant["if"] = {"f": "plan_expose"}
    _, issues = simulate(Game.model_validate(game_data), ValidationSettings())
    assert [i.code for i in issues] == ["RECALL_UNBACKED"]
    assert issues[0].owner == "recall"


def test_skewed_endings_warn(game: Game) -> None:
    _, issues = simulate(game, ValidationSettings(ending_share_max=0.4))
    skew = [i for i in issues if i.code == "ENDING_SKEW"]
    assert skew and all(i.severity == "warning" for i in skew)


def test_unreachable_ending(game_data: dict[str, Any]) -> None:
    game_data["endings"].insert(0, {"id": "always", "title": "A", "text": "t"})
    _, issues = simulate(Game.model_validate(game_data), ValidationSettings())
    assert {i.code for i in issues if i.severity == "error"} == {"ENDING_UNREACHABLE"}
