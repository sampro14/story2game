"""Headless playthroughs: play a fixed list of picks and record what was shown.

Used for golden-route fixtures that the JavaScript runtime must reproduce
exactly (see ``tests/runtime/engine.test.mjs``).
"""

from __future__ import annotations

import random
from typing import Any

from story2game.engine.interpreter import (
    apply_choice,
    initial_state,
    note_recall,
    pick_ending,
    resolve,
)
from story2game.schemas.game import Beat, Game, beat_ref


def play_route(game: Game, picks: list[int]) -> dict[str, Any]:
    """Play ``picks`` (one index per choice scene) and return a trace."""
    st = initial_state(game)
    lines: list[str] = []
    remaining = list(picks)

    def show(beats: list[Beat], refs: list[str]) -> None:
        for ref, beat in zip(refs, beats, strict=True):
            resolved = resolve(beat, st)
            if resolved is None:
                continue
            lines.append(f"{ref}.{resolved.line_suffix}")
            note_recall(st, resolved)

    for scene in game.scenes:
        show(scene.beats, [beat_ref(scene.id, i) for i in range(len(scene.beats))])
        if scene.choices:
            k = remaining.pop(0)
            choice = scene.choices[k]
            st = apply_choice(st, choice)
            show(choice.reply, [beat_ref(scene.id, j, k) for j in range(len(choice.reply))])

    ending = pick_ending(game, st)
    return {
        "picks": picks,
        "ending": ending.id if ending else None,
        "recalls": st.recalls,
        "rel": st.rel,
        "flags": sorted(st.flags),
        "lines": lines,
    }


def golden_routes(game: Game, n_random: int = 9, seed: int = 7) -> list[dict[str, Any]]:
    """Deterministic set of routes: all-first, all-second, all-third, plus seeded random."""
    sizes = [len(s.choices) for s in game.scenes if s.choices]
    rng = random.Random(seed)
    routes = [[min(k, n - 1) for n in sizes] for k in range(3)]
    routes += [[rng.randrange(n) for n in sizes] for _ in range(n_random)]
    return [play_route(game, picks) for picks in routes]
