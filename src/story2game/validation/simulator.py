"""Path simulator: plays every choice path and reports how the game behaves.

Scenes are linear and only lines and endings branch, so two paths that reach
the same (trust, flags, memories) state behave identically from then on. The
simulator merges them and carries a path count, which keeps it exact while
staying fast far beyond the 3^7 = 2,187 paths of the reference game.
"""

from __future__ import annotations

from dataclasses import dataclass

from story2game.config import ValidationSettings
from story2game.engine import PlayState, apply_choice, initial_state, note_recall, resolve
from story2game.engine.interpreter import pick_ending
from story2game.schemas.game import Beat, Game, beat_ref
from story2game.schemas.report import EndingStat, Issue, SampleRoute, SimulationReport

StateKey = tuple[tuple[tuple[str, int], ...], frozenset[str], frozenset[str]]


@dataclass
class _Bucket:
    state: PlayState
    paths: int
    recall_sum: int
    route: list[tuple[str, int]]
    route_recalls: int


def _play(
    beats: list[Beat], st: PlayState, refs: list[str], unbacked: set[tuple[str, str]], scene_id: str
) -> int:
    """Resolve beats in order; return recalls counted. Records unbacked recalls."""
    before = len(st.recalls)
    for ref, beat in zip(refs, beats, strict=True):
        resolved = resolve(beat, st)
        if resolved is not None and not note_recall(st, resolved):
            unbacked.add((scene_id, f"{ref} recalls '{resolved.recall}'"))
    return len(st.recalls) - before


def _merge(
    into: dict[StateKey, _Bucket],
    st: PlayState,
    paths: int,
    recall_sum: int,
    route: list[tuple[str, int]],
    route_recalls: int,
) -> None:
    st.recalls = []
    key = st.key()
    found = into.get(key)
    if found is None:
        into[key] = _Bucket(st, paths, recall_sum, route, route_recalls)
    else:
        found.paths += paths
        found.recall_sum += recall_sum


def simulate(game: Game, settings: ValidationSettings) -> tuple[SimulationReport, list[Issue]]:
    issues: list[Issue] = []
    unbacked: set[tuple[str, str]] = set()
    start = initial_state(game)
    buckets: dict[StateKey, _Bucket] = {start.key(): _Bucket(start, 1, 0, [], 0)}
    choice_scenes = 0

    for scene in game.scenes:
        nxt: dict[StateKey, _Bucket] = {}
        beat_refs = [beat_ref(scene.id, i) for i in range(len(scene.beats))]
        if scene.choices:
            choice_scenes += 1
        for bucket in buckets.values():
            st = bucket.state.copy()
            st.recalls = []
            base = _play(scene.beats, st, beat_refs, unbacked, scene.id)
            if not scene.choices:
                _merge(
                    nxt,
                    st,
                    bucket.paths,
                    bucket.recall_sum + base * bucket.paths,
                    bucket.route,
                    bucket.route_recalls + base,
                )
                continue
            for k, choice in enumerate(scene.choices):
                after = apply_choice(st, choice)
                refs = [beat_ref(scene.id, j, k) for j in range(len(choice.reply))]
                extra = _play(choice.reply, after, refs, unbacked, scene.id)
                rec = base + extra
                _merge(
                    nxt,
                    after,
                    bucket.paths,
                    bucket.recall_sum + rec * bucket.paths,
                    [*bucket.route, (scene.id, k)],
                    bucket.route_recalls + rec,
                )
        buckets = nxt
        if len(buckets) > settings.max_states:
            issues.append(
                Issue(
                    owner="design",
                    code="SIM_LIMIT",
                    severity="warning",
                    msg=f"stopped after {scene.id}: {len(buckets)} distinct states",
                )
            )
            break

    for scene_id, what in sorted(unbacked):
        issues.append(
            Issue(
                owner="recall",
                code="RECALL_UNBACKED",
                scene=scene_id,
                msg=f"{what} on a path where that memory was never written",
            )
        )

    total = sum(b.paths for b in buckets.values())
    counts = {e.id: 0 for e in game.endings}
    routes: dict[str, SampleRoute] = {}
    stuck = 0
    recall_total = 0
    for bucket in buckets.values():
        recall_total += bucket.recall_sum
        ending = pick_ending(game, bucket.state)
        if ending is None:
            stuck += bucket.paths
            continue
        counts[ending.id] += bucket.paths
        routes.setdefault(
            ending.id,
            SampleRoute(
                picks=[_pick_label(game, sid, k) for sid, k in bucket.route],
                ending=ending.id,
                recalls=bucket.route_recalls,
            ),
        )

    stats = [
        EndingStat(
            id=e.id,
            title=e.title,
            paths=counts[e.id],
            share=round(counts[e.id] / total, 4) if total else 0.0,
        )
        for e in game.endings
    ]
    issues.extend(_ending_issues(stats, stuck, settings))
    report = SimulationReport(
        paths=total,
        merged_states=len(buckets),
        choice_scenes=choice_scenes,
        stuck_paths=stuck,
        avg_recalls=round(recall_total / total, 2) if total else 0.0,
        endings=stats,
        sample_routes=list(routes.values())[: settings.sample_routes],
    )
    return report, issues


def _pick_label(game: Game, scene_id: str, k: int) -> str:
    scene = game.scene(scene_id)
    text = scene.choices[k].t if scene else "?"
    return f"{scene_id}: {text}"


def _ending_issues(
    stats: list[EndingStat], stuck: int, settings: ValidationSettings
) -> list[Issue]:
    issues: list[Issue] = []
    if stuck:
        issues.append(
            Issue(
                owner="design",
                code="STUCK",
                msg=f"{stuck} paths reach no ending; the last ending needs no condition",
            )
        )
    for stat in stats:
        if stat.paths == 0:
            issues.append(
                Issue(
                    owner="design",
                    code="ENDING_UNREACHABLE",
                    msg=f"ending '{stat.id}' is reached by no path",
                )
            )
        elif not settings.ending_share_min <= stat.share <= settings.ending_share_max:
            issues.append(
                Issue(
                    owner="design",
                    code="ENDING_SKEW",
                    severity="warning",
                    msg=f"ending '{stat.id}' gets {stat.share:.1%} of paths; aim for "
                    f"{settings.ending_share_min:.0%}-{settings.ending_share_max:.0%}",
                )
            )
    return issues
