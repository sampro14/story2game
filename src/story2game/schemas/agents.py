"""Structured outputs of each agent. Every model call is bound to one of these."""

from __future__ import annotations

from pydantic import Field

from story2game.schemas.common import Cam, Emotion, Model, Music, Sfx
from story2game.schemas.game import Beat, Ending, Scene


class EpisodeDesign(Model):
    """Scene designer output for one episode. Endings come with the last episode."""

    scenes: list[Scene]
    endings: list[Ending] = Field(default_factory=list)


class RecallRewrite(Model):
    """Recall writer output: the scene's beats with memory-aware variants added."""

    scene: str
    beats: list[Beat]


class DirectionTag(Model):
    line: str = Field(description="beat address, e.g. e1s3.b0 or e1s3.c1.r0")
    emotion: Emotion | None = None
    cam: Cam | None = None
    sfx: Sfx | None = None
    music: Music | None = None


class DirectionPlan(Model):
    tags: list[DirectionTag]


class CharacterLook(Model):
    id: str
    look: str = Field(description="visual description reused for every portrait")
    palette: list[str] = Field(
        default_factory=list, description="hex colours: skin, hair, outfit, accent"
    )


class BackgroundPrompt(Model):
    id: str
    prompt: str
    palette: list[str] = Field(default_factory=list, description="hex colours: sky, mid, floor")


class AudioPrompt(Model):
    id: str
    prompt: str


class ArtDirection(Model):
    style: str
    characters: list[CharacterLook]
    backgrounds: list[BackgroundPrompt]
    audio: list[AudioPrompt] = Field(default_factory=list)


class SceneScore(Model):
    scene: str
    voice: int = Field(ge=1, le=5, description="characters stay in voice")
    recall: int = Field(ge=1, le=5, description="recall lines clearly reference the memory")
    drama: int = Field(ge=1, le=5, description="the scene ends with tension")
    notes: str = ""


class JudgeReport(Model):
    scores: list[SceneScore]
