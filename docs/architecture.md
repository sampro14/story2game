# Architecture

story2game has two halves: an **offline build pipeline** (Python, LangGraph,
FastAPI) that turns scripts into data, and an **online runtime** (a static web
page) that plays that data. They share one contract: `game.json`.

## Build pipeline

### Graph

| Node | Reads | Writes | Retries |
| --- | --- | --- | --- |
| `ingest` | scripts | `bible`, `pending.design` | internally, up to `max_attempts`, on bible checks |
| `design` | bible, `pending.design`, design errors | `scenes`, `endings`, `pending.recall/direct` | per failing episode |
| `recall` | scenes, `pending.recall`, recall errors | scene beats with variants | per failing scene |
| `direct` | `pending.direct` | emotion / cam / music / sfx tags | re-directs only rewritten scenes |
| `validate` | everything | `errors`, `warnings`, `report`, `pending` | n/a |
| `judge` | scenes | soft scores (small model) | n/a |
| `human_review` | errors | `review` (via `interrupt`) | n/a |
| `art` | scenes, bible | asset manifest + files | n/a |
| `package` | everything | `game.json`, `manifest.json`, `report.json` | n/a |

`route_after_validate` sends design errors to `design` first (a redesign changes
everything downstream), then recall errors to `recall`. When an owner has used
`pipeline.max_attempts` runs, or an error has no agent owner, the build goes to
`human_review`.

State is plain JSON, so any LangGraph checkpointer can persist it. The runner
builds a fresh graph per run (so per-build token usage is accurate) over a shared
checkpointer (so a paused build can be resumed by id).

### Surgical retries

The validator turns every problem into an `Issue`:

```json
{"owner": "recall", "scene": "e2s1", "code": "WITNESS",
 "msg": "kavya recalls m_lie but m_lie.who = ['vikram']"}
```

`validate` converts issues into `pending` work: episodes to redesign, scenes to
rewrite. A retried agent receives only its own errors and the failing objects.

### Hard checks

| Code | Owner | Meaning |
| --- | --- | --- |
| `SCHEMA` | design / recall | does not parse into the Pydantic model |
| `REF_SPEAKER`, `REF_FX`, `REF_WHO`, `REF_CAST`, `REF_BG`, `REF_FLAG`, `REF_REL` | design / recall | reference to something that does not exist |
| `REF_RECALL`, `RECALL_ORDER` | recall | recalls an unknown memory, or one written later |
| `WITNESS` | recall | speaker recalls a memory they did not witness |
| `RECALL_UNBACKED` | recall | (simulator) a recall line plays on a path where the memory was never written |
| `SPOILER` | design / recall | a line mentions a secret's keyword before its speaker knows it |
| `CHOICE_COUNT`, `CHOICE_MEMORY`, `CHOICE_FLAGS`, `FX_RANGE`, `SCENE_COUNT` | design | design rules from config |
| `ENDING_FALLBACK`, `STUCK`, `ENDING_UNREACHABLE` | design | endings: last is unconditional; every path ends; every ending is reachable |
| `ENDING_SKEW` (warning) | design | an ending is reached by fewer than 10% or more than 60% of paths |

### Path simulator

Scenes are linear; only lines and endings branch. Two paths that reach the same
`(trust, flags, memories)` state behave identically from then on, so the simulator
keeps one bucket per state with a path count and a recall sum. That keeps it exact
(the reference game's 3^7 = 2,187 paths) while scaling to games where brute force
would not.

## LLM layer

`AnthropicProvider` streams each request with `output_format=<Pydantic model>`,
so replies are constrained to the schema and parsed by the SDK. It uses the
strong model for writing and the fast model for the judge, sets effort per role,
and enables server-side refusal fallbacks. If the API rejects a schema, the provider
falls back to schema-in-prompt JSON and re-asks with the validation errors.

`ReplayProvider` answers from `examples/<game>/fixtures/<key>[@<attempt>].json`.
Every request has a stable key (`design.ep1`, `recall.e2s1`), so a fixture can
script a failure on attempt 1 and a fix on attempt 2.

## Assets

`AssetService` derives the manifest from the game: backgrounds per location,
portraits per (character, emotion) actually used, ambience / music / SFX per tag,
and voice per line id. Each file is generated once and cached by a hash of
`(generator, kind, spec)`. Placeholder generators draw deterministic SVG art from
the art director's look and palette, and synthesise small WAV loops, so offline
builds look and sound like a game.

## Runtime

| Module | Job |
| --- | --- |
| `engine.js` | pure interpreter: conditions, variant resolution, effects, endings, save store |
| `render2d.js` | backgrounds, expression portraits, camera moves, recall toasts, trust meters, cards |
| `audio.js` | ambience per scene, music per mood, SFX per tag, voice with ducking |
| `main.js` | loader and game loop; saves at scene boundaries, continues between episodes |
| `studio.html` | upload, live build timeline, review, report, play |

A three.js renderer (v2) only needs to implement the renderer interface.
