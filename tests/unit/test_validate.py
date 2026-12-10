from __future__ import annotations

from typing import Any

import pytest

from story2game.config import PipelineSettings
from story2game.schemas import Game, StoryBible
from story2game.validation import parse_game, validate_game


def codes(report: Any) -> set[str]:
    return {i.code for i in report.errors}


def test_example_passes_every_hard_check(game: Game, bible: StoryBible) -> None:
    report = validate_game(game, bible)
    assert report.ok, report.errors
    assert report.warnings == []


def test_witness_rule_matches_the_design_doc_example(
    game_data: dict[str, Any], bible: StoryBible
) -> None:
    # Kavya recalls the lie told to Vikram, which she never witnessed.
    kavya_beat = game_data["scenes"][5]["beats"][1]
    kavya_beat["v"].insert(
        0, {"if": {"f": "lied_vikram"}, "t": "Why did you lie to Vikram?", "r": "m_lie"}
    )
    report = validate_game(Game.model_validate(game_data), bible)
    witness = [i for i in report.errors if i.code == "WITNESS"]
    assert len(witness) == 1
    assert witness[0].owner == "recall"
    assert witness[0].scene == "e2s1"
    assert witness[0].msg == "kavya recalls m_lie but m_lie.who = ['vikram']"


def test_spoiler_is_caught(game_data: dict[str, Any], bible: StoryBible) -> None:
    # Arjun learns about the land deal in episode 2; he cannot mention it in episode 1.
    game_data["scenes"][3]["beats"][2]["t"] = "It's about Papa's land deal, isn't it?"
    report = validate_game(Game.model_validate(game_data), bible)
    spoiler = [i for i in report.errors if i.code == "SPOILER"]
    assert spoiler and spoiler[0].scene == "e1s4"
    assert "father_fraud" in spoiler[0].msg


def test_player_cannot_name_the_blackmailer_early(
    game_data: dict[str, Any], bible: StoryBible
) -> None:
    game_data["scenes"][2]["choices"][0]["t"] = "Who is Rohan, Vikram?"
    assert "SPOILER" in codes(validate_game(Game.model_validate(game_data), bible))


def test_recall_must_point_to_an_earlier_memory(game_data: dict[str, Any]) -> None:
    beat = game_data["scenes"][0]["beats"][1]
    beat["v"] = [{"if": {"f": "confronted"}, "t": "...", "r": "m_confront"}]
    report = validate_game(Game.model_validate(game_data))
    assert "RECALL_ORDER" in codes(report)


def test_reference_errors(game_data: dict[str, Any]) -> None:
    scene = game_data["scenes"][0]
    scene["beats"][0]["s"] = "ghost"
    scene["choices"][0]["fx"] = {"nobody": 5}
    scene["choices"][0]["mem"]["who"] = ["nobody"]
    game_data["endings"][0]["if"] = {"f": "never_set"}
    found = codes(validate_game(Game.model_validate(game_data)))
    assert {"REF_SPEAKER", "REF_FX", "REF_WHO", "REF_FLAG"} <= found


def test_design_rules(game_data: dict[str, Any]) -> None:
    scene = game_data["scenes"][0]
    scene["choices"][0]["fx"] = {"kavya": 40}
    scene["choices"][1]["set"] = []
    scene["choices"][2].pop("mem")
    found = codes(validate_game(Game.model_validate(game_data)))
    assert {"FX_RANGE", "CHOICE_FLAGS", "CHOICE_MEMORY"} <= found


def test_choice_count_respects_settings(game: Game) -> None:
    report = validate_game(game, pipeline=PipelineSettings(choices_per_scene=2))
    assert "CHOICE_COUNT" in codes(report)


def test_missing_fallback_ending_makes_paths_stuck(game_data: dict[str, Any]) -> None:
    game_data["endings"][-1]["if"] = {"f": "paid"}
    found = codes(validate_game(Game.model_validate(game_data)))
    assert {"ENDING_FALLBACK", "STUCK"} <= found


def test_schema_errors_are_routed(game_data: dict[str, Any]) -> None:
    game_data["scenes"][2]["beats"][1]["v"][0]["if"] = {}
    game, issues = parse_game(game_data)
    assert game is None
    assert issues[0].code == "SCHEMA"
    assert issues[0].scene == "e1s3"
    assert issues[0].owner == "recall"


@pytest.mark.parametrize("bad_cast", [["kavya", "stranger"]])
def test_cast_must_be_characters(game_data: dict[str, Any], bad_cast: list[str]) -> None:
    game_data["scenes"][0]["cast"] = bad_cast
    assert "REF_CAST" in codes(validate_game(Game.model_validate(game_data)))
