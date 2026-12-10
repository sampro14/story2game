"""Hard checks. Each check is a small function registered in ``CHECKS``.

Every check returns machine-readable :class:`Issue` objects whose ``owner`` names
the agent that must fix them, so the graph can route errors surgically.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from story2game.config import PipelineSettings
from story2game.schemas.bible import StoryBible
from story2game.schemas.common import SYSTEM_SPEAKERS, Condition
from story2game.schemas.game import Game, Scene, iter_beats, iter_lines
from story2game.schemas.report import Issue, Owner


@dataclass(frozen=True)
class CheckContext:
    game: Game
    bible: StoryBible | None
    settings: PipelineSettings


Check = Callable[[CheckContext], Iterator[Issue]]
CHECKS: list[Check] = []


def check(fn: Check) -> Check:
    """Register a hard check."""
    CHECKS.append(fn)
    return fn


def _speakers(ctx: CheckContext) -> set[str]:
    return ctx.game.character_ids() | {ctx.game.player.id} | SYSTEM_SPEAKERS


def _set_flags(game: Game) -> set[str]:
    return {flag for scene in game.scenes for ch in scene.choices for flag in ch.set}


@check
def unique_ids(ctx: CheckContext) -> Iterator[Issue]:
    for scene_id, n in Counter(s.id for s in ctx.game.scenes).items():
        if n > 1:
            yield Issue(
                owner="design",
                code="DUPLICATE_SCENE",
                scene=scene_id,
                msg=f"scene id {scene_id} is used {n} times",
            )
    mem_ids = Counter(ch.mem.id for s in ctx.game.scenes for ch in s.choices if ch.mem is not None)
    for mem_id, n in mem_ids.items():
        if n > 1:
            yield Issue(
                owner="design",
                code="DUPLICATE_MEMORY",
                msg=f"memory id {mem_id} is written by {n} choices",
            )


@check
def references(ctx: CheckContext) -> Iterator[Issue]:
    game = ctx.game
    chars = game.character_ids()
    speakers = _speakers(ctx)
    flags = _set_flags(game)
    memories = game.memories()
    locations = {loc.id for loc in ctx.bible.locations} if ctx.bible else set()

    for idx, scene in enumerate(game.scenes):
        if locations and scene.bg not in locations:
            yield Issue(
                owner="design",
                code="REF_BG",
                scene=scene.id,
                msg=f"bg '{scene.bg}' is not a location in the story bible",
            )
        for unknown in sorted(set(scene.cast) - chars):
            yield Issue(
                owner="design",
                code="REF_CAST",
                scene=scene.id,
                msg=f"cast member '{unknown}' is not a character",
            )
        for ref, beat in iter_beats(scene):
            owner: Owner = "recall" if beat.v else "design"
            if beat.s not in speakers:
                yield Issue(
                    owner=owner,
                    code="REF_SPEAKER",
                    scene=scene.id,
                    msg=f"{ref}: unknown speaker '{beat.s}'",
                )
            for variant in beat.v or []:
                yield from _condition_refs(variant.if_, chars, flags, "recall", scene.id, ref)
                if variant.r is None:
                    continue
                written = memories.get(variant.r)
                if written is None:
                    yield Issue(
                        owner="recall",
                        code="REF_RECALL",
                        scene=scene.id,
                        msg=f"{ref}: recalls unknown memory '{variant.r}'",
                    )
                elif written[0] >= idx:
                    yield Issue(
                        owner="recall",
                        code="RECALL_ORDER",
                        scene=scene.id,
                        msg=f"{ref}: recalls '{variant.r}' before it is written",
                    )
        for k, choice in enumerate(scene.choices):
            for char in sorted(set(choice.fx) - chars):
                yield Issue(
                    owner="design",
                    code="REF_FX",
                    scene=scene.id,
                    msg=f"choice {k}: trust effect on unknown character '{char}'",
                )
            if choice.mem is not None:
                for who in sorted(set(choice.mem.who) - chars):
                    yield Issue(
                        owner="design",
                        code="REF_WHO",
                        scene=scene.id,
                        msg=f"choice {k}: witness '{who}' is not a character",
                    )

    for ending in game.endings:
        yield from _condition_refs(ending.if_, chars, flags, "design", None, f"ending {ending.id}")


def _condition_refs(
    cond: Condition | None,
    chars: set[str],
    flags: set[str],
    owner: Owner,
    scene: str | None,
    where: str,
) -> Iterator[Issue]:
    if cond is None:
        return
    for flag in sorted(cond.flags() - flags):
        yield Issue(
            owner=owner,
            code="REF_FLAG",
            scene=scene,
            msg=f"{where}: condition reads flag '{flag}' that no choice sets",
        )
    for char in sorted(cond.characters() - chars):
        yield Issue(
            owner=owner,
            code="REF_REL",
            scene=scene,
            msg=f"{where}: condition reads trust of unknown character '{char}'",
        )


@check
def witness_rule(ctx: CheckContext) -> Iterator[Issue]:
    """A speaker may only recall a memory they witnessed."""
    memories = ctx.game.memories()
    for scene in ctx.game.scenes:
        for _ref, beat in iter_beats(scene):
            for variant in beat.v or []:
                if variant.r is None or variant.r not in memories:
                    continue
                mem = memories[variant.r][1]
                if beat.s not in mem.who:
                    yield Issue(
                        owner="recall",
                        code="WITNESS",
                        scene=scene.id,
                        msg=f"{beat.s} recalls {mem.id} but {mem.id}.who = {mem.who}",
                    )


@check
def design_rules(ctx: CheckContext) -> Iterator[Issue]:
    cfg = ctx.settings
    for scene in ctx.game.scenes:
        yield from _choice_rules(scene, cfg)

    per_episode = Counter(s.ep for s in ctx.game.scenes)
    for ep, n in sorted(per_episode.items()):
        if not cfg.min_scenes_per_episode <= n <= cfg.max_scenes_per_episode:
            yield Issue(
                owner="design",
                code="SCENE_COUNT",
                msg=f"episode {ep} has {n} scenes; expected "
                f"{cfg.min_scenes_per_episode}-{cfg.max_scenes_per_episode}",
            )
    if ctx.bible is not None:
        known = {e.n for e in ctx.bible.episodes}
        for ep in sorted(set(per_episode) - known):
            yield Issue(
                owner="design",
                code="REF_EPISODE",
                msg=f"scenes reference episode {ep}, which the bible does not have",
            )

    endings = ctx.game.endings
    if not endings:
        yield Issue(owner="design", code="NO_ENDINGS", msg="the game has no endings")
    elif endings[-1].if_ is not None:
        yield Issue(
            owner="design",
            code="ENDING_FALLBACK",
            msg=f"last ending '{endings[-1].id}' must have no condition",
        )


def _choice_rules(scene: Scene, cfg: PipelineSettings) -> Iterator[Issue]:
    n = len(scene.choices)
    if n not in (0, cfg.choices_per_scene):
        yield Issue(
            owner="design",
            code="CHOICE_COUNT",
            scene=scene.id,
            msg=f"scene has {n} choices; expected 0 or {cfg.choices_per_scene}",
        )
    intents = [c.intent for c in scene.choices if c.intent is not None]
    if len(intents) != len(set(intents)):
        yield Issue(
            owner="design",
            code="CHOICE_INTENT",
            scene=scene.id,
            severity="warning",
            msg="choices should have distinct intents (open, guarded, bold)",
        )
    for k, choice in enumerate(scene.choices):
        if choice.mem is None:
            yield Issue(
                owner="design",
                code="CHOICE_MEMORY",
                scene=scene.id,
                msg=f"choice {k} writes no memory",
            )
        if not 1 <= len(choice.set) <= 2:
            yield Issue(
                owner="design",
                code="CHOICE_FLAGS",
                scene=scene.id,
                msg=f"choice {k} sets {len(choice.set)} flags; expected 1-2",
            )
        for char, delta in choice.fx.items():
            if abs(delta) > cfg.fx_limit:
                yield Issue(
                    owner="design",
                    code="FX_RANGE",
                    scene=scene.id,
                    msg=f"choice {k}: {char} {delta:+d} is outside ±{cfg.fx_limit}",
                )


@check
def spoilers(ctx: CheckContext) -> Iterator[Issue]:
    """No line in episode N may mention a secret its speaker learns after N."""
    bible = ctx.bible
    if bible is None or not bible.secrets:
        return
    player = ctx.game.player.id
    patterns = {
        s.id: [re.compile(rf"\b{re.escape(k)}\b", re.IGNORECASE) for k in s.keywords]
        for s in bible.secrets
    }
    for line in iter_lines(ctx.game.scenes, player):
        for secret in bible.secrets:
            if not any(p.search(line.text) for p in patterns[secret.id]):
                continue
            if line.speaker in ctx.game.character_ids():
                learns = secret.known_by.get(line.speaker)
            else:  # narrator, phone and the player reveal things to the player
                learns = secret.known_by.get(player, secret.revealed_to_player)
            if learns is None or learns > line.ep:
                when = "never" if learns is None else f"in episode {learns}"
                yield Issue(
                    owner="recall" if line.in_variant else "design",
                    code="SPOILER",
                    scene=line.scene_id,
                    msg=f"{line.line_id}: {line.speaker} mentions secret '{secret.id}' "
                    f"in episode {line.ep} but learns it {when}",
                )
