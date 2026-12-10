"""Scene JSON: the data the runtime plays. Agents write this; they never write code."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from pydantic import Field, model_validator

from story2game.schemas.bible import Player
from story2game.schemas.common import Cam, Condition, Emotion, Intent, Model, Music, Sfx

SCHEMA_VERSION = "1.0"


class Variant(Model):
    """A memory-aware alternative line. The first variant whose ``if`` passes is shown."""

    if_: Condition = Field(alias="if")
    t: str
    r: str | None = Field(default=None, description="id of the memory this line recalls")


class Beat(Model):
    """One line. ``s`` is the speaker: ``narr``, ``phone``, the player id or a character id."""

    s: str
    t: str | None = Field(default=None, description="default line when no variant matches")
    v: list[Variant] | None = None
    emotion: Emotion | None = None
    cam: Cam | None = None
    sfx: Sfx | None = None
    music: Music | None = None

    @model_validator(mode="after")
    def _has_text(self) -> Beat:
        if self.t is None and not self.v:
            raise ValueError("a beat needs a default line 't' or at least one variant")
        return self


class Memory(Model):
    id: str = Field(pattern=r"^m_[a-z0-9_]+$")
    who: list[str] = Field(description="characters who witnessed it and may recall it later")
    t: str


class Choice(Model):
    t: str
    intent: Intent | None = None
    fx: dict[str, int] = Field(default_factory=dict, description="trust changes per character")
    set: list[str] = Field(default_factory=list, description="story flags this choice sets")
    mem: Memory | None = None
    reply: list[Beat] = Field(default_factory=list)


class Scene(Model):
    id: str = Field(pattern=r"^e\d+s\d+$")
    ep: int = Field(ge=1)
    bg: str
    place: str
    cast: list[str] = Field(default_factory=list)
    ambience: str | None = None
    beats: list[Beat]
    choices: list[Choice] = Field(default_factory=list)


class Ending(Model):
    id: str
    title: str
    text: str
    if_: Condition | None = Field(default=None, alias="if")
    music: Music | None = None


class Episode(Model):
    n: int
    title: str
    cliffhanger: str


class GameCharacter(Model):
    id: str
    name: str
    role: str
    start_trust: int = Field(ge=0, le=100)


class Game(Model):
    schema_version: str = SCHEMA_VERSION
    title: str
    logline: str = ""
    player: Player
    characters: list[GameCharacter]
    episodes: list[Episode]
    scenes: list[Scene]
    endings: list[Ending]

    def character_ids(self) -> set[str]:
        return {c.id for c in self.characters}

    def scene(self, scene_id: str) -> Scene | None:
        return next((s for s in self.scenes if s.id == scene_id), None)

    def memories(self) -> dict[str, tuple[int, Memory]]:
        """memory id -> (index of the scene that writes it, memory)."""
        out: dict[str, tuple[int, Memory]] = {}
        for idx, scene in enumerate(self.scenes):
            for choice in scene.choices:
                if choice.mem is not None:
                    out.setdefault(choice.mem.id, (idx, choice.mem))
        return out


@dataclass(frozen=True)
class LineRef:
    """One displayable line with a stable id (used for voice files and checks)."""

    line_id: str
    beat_ref: str
    scene_id: str
    ep: int
    speaker: str
    text: str
    recall: str | None
    in_variant: bool


def beat_ref(scene_id: str, beat_idx: int, choice_idx: int | None = None) -> str:
    """Address of a beat: ``e1s3.b0`` or ``e1s3.c1.r0`` for a reply beat."""
    if choice_idx is None:
        return f"{scene_id}.b{beat_idx}"
    return f"{scene_id}.c{choice_idx}.r{beat_idx}"


def iter_beats(scene: Scene) -> Iterator[tuple[str, Beat]]:
    """Every beat of a scene, including choice replies, with its address."""
    for i, beat in enumerate(scene.beats):
        yield beat_ref(scene.id, i), beat
    for k, choice in enumerate(scene.choices):
        for j, beat in enumerate(choice.reply):
            yield beat_ref(scene.id, j, k), beat


def iter_lines(scenes: list[Scene], player_id: str = "you") -> Iterator[LineRef]:
    """Every line a player can see: defaults, variants, replies and choice texts."""
    for scene in scenes:
        for ref, beat in iter_beats(scene):
            for j, variant in enumerate(beat.v or []):
                yield LineRef(
                    f"{ref}.v{j}", ref, scene.id, scene.ep, beat.s, variant.t, variant.r, True
                )
            if beat.t is not None:
                yield LineRef(f"{ref}.d", ref, scene.id, scene.ep, beat.s, beat.t, None, False)
        for k, choice in enumerate(scene.choices):
            ref = f"{scene.id}.c{k}"
            yield LineRef(f"{ref}.t", ref, scene.id, scene.ep, player_id, choice.t, None, False)
