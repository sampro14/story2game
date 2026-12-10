"""Python port of the runtime interpreter.

It has exactly the semantics of ``runtime/engine.js`` (a parity test enforces
this), so the validator and path simulator judge the game the player will see.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from story2game.schemas.common import Condition
from story2game.schemas.game import Beat, Choice, Ending, Game

TRUST_MIN, TRUST_MAX = 0, 100


@dataclass
class PlayState:
    rel: dict[str, int]
    flags: set[str] = field(default_factory=set)
    mem: list[str] = field(default_factory=list)
    recalls: list[str] = field(default_factory=list)

    def copy(self) -> PlayState:
        return PlayState(dict(self.rel), set(self.flags), list(self.mem), list(self.recalls))

    def key(self) -> tuple[tuple[tuple[str, int], ...], frozenset[str], frozenset[str]]:
        """Hashable identity used to merge equivalent paths in the simulator."""
        return tuple(sorted(self.rel.items())), frozenset(self.flags), frozenset(self.mem)


@dataclass(frozen=True)
class ResolvedBeat:
    speaker: str
    text: str
    recall: str | None
    beat: Beat
    variant: int | None = None

    @property
    def line_suffix(self) -> str:
        """``v<i>`` for a variant, ``d`` for the default line."""
        return "d" if self.variant is None else f"v{self.variant}"


def initial_state(game: Game) -> PlayState:
    return PlayState(rel={c.id: c.start_trust for c in game.characters})


def evaluate(cond: Condition | None, st: PlayState) -> bool:
    """Evaluate a condition. ``None`` is always true."""
    if cond is None:
        return True
    if cond.f is not None:
        return cond.f in st.flags
    if cond.rel is not None:
        char, threshold = cond.rel
        return st.rel.get(char, 0) >= threshold
    if cond.any is not None:
        return any(evaluate(c, st) for c in cond.any)
    if cond.all is not None:
        return all(evaluate(c, st) for c in cond.all)
    return True  # pragma: no cover - the schema forbids empty conditions


def resolve(beat: Beat, st: PlayState) -> ResolvedBeat | None:
    """Pick the first matching variant, else the default; ``None`` means skip."""
    for i, variant in enumerate(beat.v or []):
        if evaluate(variant.if_, st):
            return ResolvedBeat(beat.s, variant.t, variant.r, beat, i)
    if beat.t is not None:
        return ResolvedBeat(beat.s, beat.t, None, beat)
    return None


def note_recall(st: PlayState, resolved: ResolvedBeat) -> bool:
    """Count a recall if the memory exists. Returns ``False`` for an unbacked recall."""
    if resolved.recall is None:
        return True
    if resolved.recall in st.mem:
        st.recalls.append(resolved.recall)
        return True
    return False


def apply_choice(st: PlayState, choice: Choice) -> PlayState:
    """Return a new state with the choice's trust changes, flags and memory applied."""
    nxt = st.copy()
    for char, delta in choice.fx.items():
        nxt.rel[char] = max(TRUST_MIN, min(TRUST_MAX, nxt.rel.get(char, 0) + delta))
    nxt.flags.update(choice.set)
    if choice.mem is not None and choice.mem.id not in nxt.mem:
        nxt.mem.append(choice.mem.id)
    return nxt


def pick_ending(game: Game, st: PlayState) -> Ending | None:
    """First ending whose condition passes."""
    return next((e for e in game.endings if evaluate(e.if_, st)), None)
