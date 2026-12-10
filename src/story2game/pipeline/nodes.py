"""Graph nodes. Each node is a closure over a :class:`PipelineContext`.

Retries are surgical: the validator records *which* episodes and scenes failed
in ``pending``, and a retried node only regenerates those, with only their own
errors as feedback.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langgraph.graph import END
from langgraph.types import Command, interrupt

from story2game.agents import AgentSet
from story2game.assets import AssetService
from story2game.config import Settings
from story2game.log import get_logger
from story2game.pipeline.state import BuildState, Pending
from story2game.schemas.agents import ArtDirection, DirectionPlan
from story2game.schemas.bible import StoryBible
from story2game.schemas.game import SCHEMA_VERSION, Ending, Game, Scene, iter_beats
from story2game.schemas.report import Issue, ValidationReport
from story2game.storage import Storage
from story2game.validation import parse_game, validate_game

log = get_logger(__name__)


class PipelineError(RuntimeError):
    pass


@dataclass(frozen=True)
class PipelineContext:
    settings: Settings
    agents: AgentSet
    storage: Storage
    assets: AssetService


# ----------------------------------------------------------------------------- helpers


def build_prefix(build_id: str) -> str:
    return f"builds/{build_id}"


def assemble_game(
    bible: StoryBible, scenes: list[dict[str, Any]], endings: list[dict[str, Any]]
) -> dict[str, Any]:
    """Combine the bible, scenes and endings into the runtime's ``game.json`` shape."""
    return {
        "schema_version": SCHEMA_VERSION,
        "title": bible.title,
        "logline": bible.logline,
        "player": bible.player.model_dump(),
        "characters": [
            {"id": c.id, "name": c.name, "role": c.role, "start_trust": c.start_trust}
            for c in bible.characters
        ],
        "episodes": [
            {"n": e.n, "title": e.title, "cliffhanger": e.cliffhanger} for e in bible.episodes
        ],
        "scenes": scenes,
        "endings": endings,
    }


def memory_context(scenes: list[Scene]) -> list[dict[str, Any]]:
    """Memories written by ``scenes``, with the flags that guarantee each one exists."""
    out: list[dict[str, Any]] = []
    for scene in scenes:
        for k, choice in enumerate(scene.choices):
            if choice.mem is None:
                continue
            out.append(
                {
                    "id": choice.mem.id,
                    "who": choice.mem.who,
                    "t": choice.mem.t,
                    "flags": choice.set,
                    "scene": scene.id,
                    "ep": scene.ep,
                    "choice": f"{scene.id}.c{k}: {choice.t}",
                }
            )
    return out


def _issues(state: BuildState, owner: str) -> list[Issue]:
    return [Issue.model_validate(e) for e in state.get("errors", []) if e["owner"] == owner]


def _bump(state: BuildState, owner: str) -> tuple[dict[str, int], int]:
    attempts = dict(state.get("attempts", {}))
    attempts[owner] = attempts.get(owner, 0) + 1
    return attempts, attempts[owner]


def _merge(*lists: list[str]) -> list[str]:
    return list(dict.fromkeys(x for items in lists for x in items))


def check_bible(bible: StoryBible, n_scripts: int) -> list[Issue]:
    issues: list[Issue] = []
    if len(bible.episodes) != n_scripts:
        issues.append(
            Issue(
                owner="ingest",
                code="EPISODE_COUNT",
                msg=f"{n_scripts} scripts but {len(bible.episodes)} episodes",
            )
        )
    known = bible.character_ids() | {bible.player.id}
    for secret in bible.secrets:
        for who in sorted(set(secret.known_by) - known):
            issues.append(
                Issue(
                    owner="ingest",
                    code="REF_SECRET",
                    msg=f"secret '{secret.id}' known_by unknown character '{who}'",
                )
            )
    if not bible.characters:
        issues.append(Issue(owner="ingest", code="NO_CHARACTERS", msg="no characters extracted"))
    return issues


def apply_direction(scenes: list[Scene], plan: DirectionPlan, targets: set[str]) -> None:
    tags = {t.line: t for t in plan.tags}
    for scene in scenes:
        if scene.id not in targets:
            continue
        for ref, beat in iter_beats(scene):
            tag = tags.get(ref)
            if tag is None:
                continue
            beat.emotion = tag.emotion if beat.s not in ("narr", "phone") else None
            beat.cam, beat.sfx, beat.music = tag.cam, tag.sfx, tag.music


# ----------------------------------------------------------------------------- nodes


def make_nodes(ctx: PipelineContext) -> dict[str, Any]:
    agents, cfg = ctx.agents, ctx.settings

    def ingest(state: BuildState) -> BuildState:
        scripts = state["scripts"]
        feedback: list[Issue] = []
        for attempt in range(1, cfg.pipeline.max_attempts + 1):
            bible = agents.ingest.run(scripts, attempt=attempt, feedback=feedback or None)
            feedback = check_bible(bible, len(scripts))
            if not feedback:
                log.info(
                    "ingested",
                    characters=len(bible.characters),
                    episodes=len(bible.episodes),
                    secrets=len(bible.secrets),
                )
                return {
                    "bible": bible.model_dump(mode="json"),
                    "pending": {"design": [e.n for e in bible.episodes]},
                    "status": "designing",
                }
        raise PipelineError(f"ingestion failed: {[i.msg for i in feedback]}")

    def design(state: BuildState) -> BuildState:
        bible = StoryBible.model_validate(state["bible"])
        attempts, attempt = _bump(state, "design")
        scenes = [Scene.model_validate(s) for s in state.get("scenes", [])]
        endings = [Ending.model_validate(e) for e in state.get("endings", [])]
        errors = _issues(state, "design")
        final_ep = max(e.n for e in bible.episodes)
        episodes = state.get("pending", {}).get("design") or [e.n for e in bible.episodes]
        redesigned: list[str] = []
        for ep in sorted(episodes):
            current = [s for s in scenes if s.ep == ep]
            ids = {s.id for s in current}
            feedback = [i for i in errors if i.scene in ids or i.scene is None]
            earlier = memory_context([s for s in scenes if s.ep < ep])
            result = agents.design.run(
                bible,
                ep,
                earlier,
                final=ep == final_ep,
                previous=current if attempt > 1 else None,
                previous_endings=endings if attempt > 1 and ep == final_ep else None,
                attempt=attempt,
                feedback=feedback or None,
            )
            new = [s.model_copy(update={"ep": ep}) for s in result.scenes]
            scenes = [s for s in scenes if s.ep < ep] + new + [s for s in scenes if s.ep > ep]
            if ep == final_ep and result.endings:
                endings = result.endings
            redesigned += [s.id for s in new]
            log.info("designed", episode=ep, scenes=len(new), attempt=attempt)

        first_memory = next((i for i, s in enumerate(scenes) if s.choices), len(scenes))
        recall_targets = [
            s.id for i, s in enumerate(scenes) if s.id in redesigned and i > first_memory
        ]
        pending: Pending = {"recall": recall_targets, "direct": redesigned}
        return {
            "scenes": [s.to_json_dict() for s in scenes],
            "endings": [e.to_json_dict() for e in endings],
            "attempts": attempts,
            "pending": pending,
            "status": "writing recalls",
        }

    def recall(state: BuildState) -> BuildState:
        bible = StoryBible.model_validate(state["bible"])
        attempts, attempt = _bump(state, "recall")
        scenes = [Scene.model_validate(s) for s in state["scenes"]]
        errors = _issues(state, "recall")
        pending = state.get("pending", {})
        targets = pending.get("recall", [])
        for idx, scene in enumerate(scenes):
            if scene.id not in targets:
                continue
            memories = memory_context(scenes[:idx])
            if not memories:
                continue
            feedback = [i for i in errors if i.scene == scene.id]
            rewrite = agents.recall.run(
                bible, scene, memories, attempt=attempt, feedback=feedback or None
            )
            scenes[idx] = scene.model_copy(update={"beats": rewrite.beats})
            log.info(
                "recall_written",
                scene=scene.id,
                attempt=attempt,
                variants=sum(len(b.v or []) for b in rewrite.beats),
            )
        return {
            "scenes": [s.to_json_dict() for s in scenes],
            "attempts": attempts,
            "pending": {
                **pending,
                "recall": [],
                "direct": _merge(pending.get("direct", []), targets),
            },
            "status": "directing",
        }

    def direct(state: BuildState) -> BuildState:
        bible = StoryBible.model_validate(state["bible"])
        scenes = [Scene.model_validate(s) for s in state["scenes"]]
        targets = set(state.get("pending", {}).get("direct", []))
        for ep in sorted({s.ep for s in scenes if s.id in targets}):
            batch = [s for s in scenes if s.ep == ep and s.id in targets]
            plan = agents.direct.run(bible, ep, batch)
            apply_direction(scenes, plan, {s.id for s in batch})
            log.info("directed", episode=ep, scenes=len(batch), tags=len(plan.tags))
        return {
            "scenes": [s.to_json_dict() for s in scenes],
            "pending": {**state.get("pending", {}), "direct": []},
            "status": "validating",
        }

    def validate(state: BuildState) -> BuildState:
        bible = StoryBible.model_validate(state["bible"])
        data = assemble_game(bible, state["scenes"], state.get("endings", []))
        game, schema_errors = parse_game(data)
        if game is None:
            report = ValidationReport(ok=False, errors=schema_errors)
        else:
            report = validate_game(game, bible, cfg.pipeline, cfg.validation)
        by_id = {s["id"]: s["ep"] for s in state["scenes"]}
        design_eps = sorted(
            {by_id[i.scene] for i in report.errors if i.owner == "design" and i.scene in by_id}
        )
        if any(i.owner == "design" and i.scene is None for i in report.errors):
            design_eps = sorted({*design_eps, max(by_id.values(), default=1)})
        recall_scenes = _merge(
            [i.scene for i in report.errors if i.owner == "recall" and i.scene is not None]
        )
        log.info(
            "validated",
            ok=report.ok,
            errors=len(report.errors),
            warnings=len(report.warnings),
            codes=sorted({i.code for i in report.errors}),
        )
        pending: Pending = {"design": design_eps, "recall": recall_scenes, "direct": []}
        return {
            "errors": [i.model_dump(mode="json") for i in report.errors],
            "warnings": [i.model_dump(mode="json") for i in report.warnings],
            "report": report.model_dump(mode="json", exclude={"judge"}),
            "pending": pending,
            "status": "valid" if report.ok else "invalid",
        }

    def judge(state: BuildState) -> BuildState:
        if not cfg.pipeline.judge:
            return {"judge": []}
        bible = StoryBible.model_validate(state["bible"])
        scenes = [Scene.model_validate(s) for s in state["scenes"]]
        scores = []
        for ep in sorted({s.ep for s in scenes}):
            result = agents.judge.run(bible, ep, [s for s in scenes if s.ep == ep])
            scores += [s.model_dump(mode="json") for s in result.scores]
        return {"judge": scores, "status": "judged"}

    def human_review(state: BuildState) -> Command[Any]:
        decision = interrupt(
            {
                "build_id": state.get("build_id"),
                "errors": state.get("errors", []),
                "warnings": state.get("warnings", []),
                "attempts": state.get("attempts", {}),
            }
        )
        approved = bool(decision.get("approved")) if isinstance(decision, dict) else bool(decision)
        review = decision if isinstance(decision, dict) else {"approved": approved}
        log.info("reviewed", approved=approved)
        if approved:
            return Command(goto="art", update={"review": review, "status": "approved"})
        return Command(goto=END, update={"review": review, "status": "rejected"})

    def art(state: BuildState) -> BuildState:
        bible = StoryBible.model_validate(state["bible"])
        game = Game.model_validate(assemble_game(bible, state["scenes"], state["endings"]))
        direction: ArtDirection = agents.art.run(bible, game.scenes)
        manifest = ctx.assets.build(game, bible, direction, build_prefix(state["build_id"]))
        return {"manifest": manifest.to_json_dict(), "status": "packaging"}

    def package(state: BuildState) -> BuildState:
        prefix = build_prefix(state["build_id"])
        bible = StoryBible.model_validate(state["bible"])
        game = Game.model_validate(assemble_game(bible, state["scenes"], state["endings"]))
        llm = agents.ingest.llm
        report = {
            **(state.get("report") or {}),
            "judge": state.get("judge", []),
            "attempts": state.get("attempts", {}),
            "review": state.get("review"),
            "llm": {
                "provider": cfg.llm.provider,
                "calls": llm.usage.calls,
                "input_tokens": llm.usage.input_tokens,
                "output_tokens": llm.usage.output_tokens,
            },
        }
        outputs = {
            "game": f"{prefix}/game.json",
            "manifest": f"{prefix}/manifest.json",
            "report": f"{prefix}/report.json",
            "bible": f"{prefix}/story_bible.json",
        }
        ctx.storage.write_json(outputs["game"], game.to_json_dict())
        ctx.storage.write_json(outputs["manifest"], state.get("manifest") or {})
        ctx.storage.write_json(outputs["report"], report)
        ctx.storage.write_json(outputs["bible"], state["bible"])
        log.info("packaged", build_id=state["build_id"], scenes=len(game.scenes))
        return {"outputs": outputs, "status": "done"}

    return {
        "ingest": ingest,
        "design": design,
        "recall": recall,
        "direct": direct,
        "validate": validate,
        "judge": judge,
        "human_review": human_review,
        "art": art,
        "package": package,
    }
