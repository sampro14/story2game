"""Regenerate tests/fixtures/golden_routes.json from the reference game.

Run after an intentional change to the example game or engine semantics:

    uv run python scripts/gen_golden_routes.py
"""

from __future__ import annotations

import json
from pathlib import Path

from story2game.engine.trace import golden_routes
from story2game.schemas import Game

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "examples" / "pay-by-friday" / "game.json"
OUT = ROOT / "tests" / "fixtures" / "golden_routes.json"


def main() -> None:
    game = Game.model_validate_json(GAME.read_text())
    OUT.write_text(json.dumps(golden_routes(game), indent=1) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
