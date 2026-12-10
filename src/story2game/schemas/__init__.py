"""Data contracts shared by the pipeline, the validator and the runtime."""

from story2game.schemas.agents import (
    ArtDirection,
    DirectionPlan,
    DirectionTag,
    EpisodeDesign,
    JudgeReport,
    RecallRewrite,
    SceneScore,
)
from story2game.schemas.bible import Character, EpisodeSummary, Location, Player, Secret, StoryBible
from story2game.schemas.common import Cam, Condition, Emotion, Intent, Music, Sfx
from story2game.schemas.game import (
    Beat,
    Choice,
    Ending,
    Episode,
    Game,
    GameCharacter,
    LineRef,
    Memory,
    Scene,
    Variant,
    iter_beats,
    iter_lines,
)
from story2game.schemas.manifest import AssetManifest
from story2game.schemas.report import Issue, SimulationReport, ValidationReport

__all__ = [
    "ArtDirection",
    "AssetManifest",
    "Beat",
    "Cam",
    "Character",
    "Choice",
    "Condition",
    "DirectionPlan",
    "DirectionTag",
    "Emotion",
    "Ending",
    "Episode",
    "EpisodeDesign",
    "EpisodeSummary",
    "Game",
    "GameCharacter",
    "Intent",
    "Issue",
    "JudgeReport",
    "LineRef",
    "Location",
    "Memory",
    "Music",
    "Player",
    "RecallRewrite",
    "Scene",
    "SceneScore",
    "Secret",
    "Sfx",
    "SimulationReport",
    "StoryBible",
    "ValidationReport",
    "Variant",
    "iter_beats",
    "iter_lines",
]
