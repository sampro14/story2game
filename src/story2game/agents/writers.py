"""The specialised agents of the build pipeline."""

from __future__ import annotations

from typing import Any

from story2game.agents.base import AGENTS, Agent
from story2game.schemas.agents import (
    ArtDirection,
    DirectionPlan,
    EpisodeDesign,
    JudgeReport,
    RecallRewrite,
)
from story2game.schemas.bible import StoryBible
from story2game.schemas.game import Ending, Scene
from story2game.schemas.report import Issue


@AGENTS.register("ingest")
class IngestAgent(Agent):
    """Scripts -> story bible."""

    name = "ingest"

    def run(
        self, scripts: list[str], *, attempt: int = 1, feedback: list[Issue] | None = None
    ) -> StoryBible:
        sections = {f"episode_script n={i}": s for i, s in enumerate(scripts, start=1)}
        return self.ask(
            "ingest",
            StoryBible,
            sections,
            attempt=attempt,
            feedback=feedback,
            task=f"Extract the story bible for these {len(scripts)} episode scripts.",
        )


@AGENTS.register("design")
class SceneDesignerAgent(Agent):
    """Bible + one episode -> scenes (and endings for the final episode)."""

    name = "design"

    def run(
        self,
        bible: StoryBible,
        episode: int,
        earlier: list[dict[str, Any]],
        *,
        final: bool,
        previous: list[Scene] | None = None,
        previous_endings: list[Ending] | None = None,
        attempt: int = 1,
        feedback: list[Issue] | None = None,
    ) -> EpisodeDesign:
        sections: dict[str, Any] = {
            "story_bible": bible,
            "episode": bible.episode(episode),
            "memories_and_flags_from_earlier_episodes": earlier,
        }
        if previous:
            sections["your_previous_design"] = {
                "scenes": [s.to_json_dict() for s in previous],
                "endings": [e.to_json_dict() for e in previous_endings or []],
            }
        task = f"Design the scenes of episode {episode}."
        if final:
            task += " This is the final episode: include the endings."
        return self.ask(
            f"design.ep{episode}",
            EpisodeDesign,
            sections,
            task=task,
            attempt=attempt,
            feedback=feedback,
        )


@AGENTS.register("recall")
class RecallWriterAgent(Agent):
    """One scene + earlier memories -> beats with memory-aware variants."""

    name = "recall"

    def run(
        self,
        bible: StoryBible,
        scene: Scene,
        memories: list[dict[str, Any]],
        *,
        attempt: int = 1,
        feedback: list[Issue] | None = None,
    ) -> RecallRewrite:
        sections = {
            "characters": [c.model_dump() for c in bible.characters],
            "secrets": [s.model_dump() for s in bible.secrets],
            "scene": scene.to_json_dict(),
            "earlier_memories": memories,
        }
        return self.ask(
            f"recall.{scene.id}",
            RecallRewrite,
            sections,
            attempt=attempt,
            feedback=feedback,
            task=f"Return scene {scene.id}'s beats with memory-aware variants added.",
        )


@AGENTS.register("direct")
class DirectorAgent(Agent):
    """Scenes of one episode -> emotion, camera, music and SFX tags per beat."""

    name = "direct"

    def run(self, bible: StoryBible, episode: int, scenes: list[Scene]) -> DirectionPlan:
        sections = {
            "characters": [{"id": c.id, "voice": c.voice} for c in bible.characters],
            "scenes": [s.to_json_dict() for s in scenes],
        }
        return self.ask(
            f"direct.ep{episode}",
            DirectionPlan,
            sections,
            task="Tag every beat and reply beat of these scenes.",
        )


@AGENTS.register("art")
class ArtDirectorAgent(Agent):
    """Bible + scenes -> prompts for backgrounds, character references and ambience."""

    name = "art"

    def run(self, bible: StoryBible, scenes: list[Scene]) -> ArtDirection:
        sections = {
            "title": bible.title,
            "characters": [{"id": c.id, "name": c.name, "role": c.role} for c in bible.characters],
            "locations": [
                loc.model_dump() for loc in bible.locations if loc.id in {s.bg for s in scenes}
            ],
            "ambience_ids": sorted({s.ambience for s in scenes if s.ambience}),
        }
        return self.ask(
            "art", ArtDirection, sections, task="Write the art direction for this game."
        )


@AGENTS.register("judge")
class JudgeAgent(Agent):
    """Soft checks: voice, recall quality and drama per scene (cheap model)."""

    name = "judge"
    role = "fast"

    def run(self, bible: StoryBible, episode: int, scenes: list[Scene]) -> JudgeReport:
        sections = {
            "characters": [{"id": c.id, "voice": c.voice} for c in bible.characters],
            "scenes": [s.to_json_dict() for s in scenes],
        }
        return self.ask(
            f"judge.ep{episode}",
            JudgeReport,
            sections,
            task=f"Score the scenes of episode {episode}.",
        )
