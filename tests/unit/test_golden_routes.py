from __future__ import annotations

import json
from pathlib import Path

from story2game.engine.trace import golden_routes, play_route
from story2game.schemas import Game

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "golden_routes.json"


def test_golden_routes_fixture_is_current(game: Game) -> None:
    """If this fails, run `uv run python scripts/gen_golden_routes.py`."""
    assert json.loads(FIXTURE.read_text()) == golden_routes(game)


def test_design_doc_trace(game: Game) -> None:
    # Confront Vikram, tell Arjun: Arjun recalls the confrontation on the terrace.
    trace = play_route(game, [0, 0, 0, 0, 0, 0, 0])
    assert trace["ending"] == "truth"
    assert trace["recalls"][0] == "m_confront"
    assert "e1s4.b1.v0" in trace["lines"]
    assert trace["rel"]["vikram"] == 40 - 5 + 5
