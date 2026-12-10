from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from story2game.schemas import Beat, Condition, Game, iter_lines


def test_example_game_parses(game: Game) -> None:
    assert game.title == "Pay by Friday"
    assert len(game.scenes) == 9
    assert sum(1 for s in game.scenes if s.choices) == 7
    assert [e.id for e in game.endings] == ["truth", "silent", "broken"]


def test_round_trip_is_lossless(game_data: dict[str, Any], game: Game) -> None:
    again = Game.model_validate(game.to_json_dict())
    assert again == game
    assert game.to_json_dict()["scenes"][2]["beats"][1]["v"][0]["if"] == {"f": "has_note"}


@pytest.mark.parametrize(
    "raw",
    [{}, {"f": "a", "rel": ["kavya", 10]}, {"any": [{"f": "a"}], "all": [{"f": "b"}]}],
)
def test_condition_needs_exactly_one_key(raw: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        Condition.model_validate(raw)


def test_condition_reports_flags_and_characters() -> None:
    cond = Condition.model_validate(
        {"all": [{"f": "a"}, {"any": [{"f": "b"}, {"rel": ["kavya", 50]}]}]}
    )
    assert cond.flags() == {"a", "b"}
    assert cond.characters() == {"kavya"}


def test_beat_needs_text_or_variants() -> None:
    with pytest.raises(ValidationError):
        Beat.model_validate({"s": "kavya"})


def test_unknown_keys_are_rejected(game_data: dict[str, Any]) -> None:
    game_data["scenes"][0]["beats"][0]["mood"] = "happy"
    with pytest.raises(ValidationError):
        Game.model_validate(game_data)


def test_line_ids_are_stable_and_unique(game: Game) -> None:
    ids = [line.line_id for line in iter_lines(game.scenes)]
    assert len(ids) == len(set(ids))
    assert "e1s3.b1.v0" in ids
    assert "e1s3.b1.d" in ids
    assert "e1s3.c0.r0.d" in ids
