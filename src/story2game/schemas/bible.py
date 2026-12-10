"""Story bible: the canon extracted from the script by the ingestion agent."""

from __future__ import annotations

from pydantic import Field, model_validator

from story2game.schemas.common import Model


class Player(Model):
    id: str = "you"
    name: str
    role: str


class Character(Model):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    name: str
    role: str
    voice: str = Field(description="How the character speaks; used to keep lines in voice.")
    start_trust: int = Field(ge=0, le=100)


class Secret(Model):
    id: str
    text: str
    keywords: list[str] = Field(
        default_factory=list,
        description="Words that reveal the secret; any line containing one is checked.",
    )
    known_by: dict[str, int] = Field(
        description="character id -> first episode in which they know the secret"
    )
    revealed_to_player: int


class Location(Model):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    name: str
    description: str


class EpisodeSummary(Model):
    n: int = Field(ge=1)
    title: str
    events: list[str]
    cliffhanger: str


class StoryBible(Model):
    title: str
    logline: str = ""
    player: Player
    characters: list[Character]
    secrets: list[Secret] = Field(default_factory=list)
    locations: list[Location] = Field(default_factory=list)
    episodes: list[EpisodeSummary]

    @model_validator(mode="after")
    def _unique_ids(self) -> StoryBible:
        ids = [c.id for c in self.characters]
        if len(ids) != len(set(ids)):
            raise ValueError("character ids must be unique")
        if self.player.id in ids:
            raise ValueError("player id must not clash with a character id")
        return self

    def character_ids(self) -> set[str]:
        return {c.id for c in self.characters}

    def character(self, char_id: str) -> Character | None:
        return next((c for c in self.characters if c.id == char_id), None)

    def episode(self, n: int) -> EpisodeSummary | None:
        return next((e for e in self.episodes if e.n == n), None)
