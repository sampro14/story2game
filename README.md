# story2game

[![CI](https://github.com/sampro14/story2game/actions/workflows/ci.yml/badge.svg)](https://github.com/sampro14/story2game/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)
[![Live demo](https://img.shields.io/badge/demo-play_in_browser-f4a340)](https://sampro14.github.io/story2game/)

**Turn a microdrama script into a playable choice game where the characters remember what you did.**

A LangGraph pipeline of specialised agents reads the episode scripts and writes
*data* (one `game.json` plus an asset manifest). A fixed, hand-written web runtime
plays any `game.json`. Agents never write game code, so every build is
validated, cheap to regenerate and safe to ship. A code validator sits inside the
graph and sends continuity errors back to the agent that caused them.

**[▶ Play the reference game in your browser](https://sampro14.github.io/story2game/)** and watch what each character remembers. No install, no API key.

![Gameplay: Kavya on the engagement stage, a three-way choice, and Arjun recalling an earlier choice on the terrace](docs/images/gameplay.png)

## Highlights

- **Characters remember.** Each choice writes a memory with witnesses. Later lines
  have memory-aware variants, and only a witness can recall a memory (the *witness
  rule*). Lines are pre-generated at build time, so there are zero model calls per
  player.
- **Validator in the loop.** Schema, references, the witness rule, spoilers
  (who knows which secret in which episode), design rules and a **path simulator**
  that plays every choice path. Errors carry an `owner` and are routed back to that
  agent; only the failing episodes or scenes are regenerated.
- **Self-correcting builds.** The offline demo reproduces the design doc's
  example: the recall writer makes Kavya remember a lie she never witnessed. The
  validator flags `WITNESS`, the graph re-runs the recall writer for that one scene,
  and the build passes.
- **Human in the loop.** After repeated failures (or always, if configured) the
  graph pauses at a LangGraph `interrupt`. A reviewer approves or rejects from the
  studio page or the API, and the build resumes from the checkpointer.
- **Swappable everything.** LLM providers, agents, asset generators, storage and
  checkpointers are created by **factories** from **YAML config**. Add an
  implementation with one decorator.
- **Runs offline for free.** A replay provider answers from recorded fixtures, so
  CI and the demo run the full graph with no API key.

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11+ (Node 20+ for runtime tests).

```bash
make install          # uv sync + pre-commit hooks
make demo             # offline end-to-end build of the example, no API key needed
make serve            # API + studio + runtime on http://localhost:8000
```

Open <http://localhost:8000> to upload scripts in the studio, or play the example
at <http://localhost:8000/play/>.

With Docker:

```bash
S2G_CONFIG=config/offline.yaml docker compose up --build   # offline replay
ANTHROPIC_API_KEY=... docker compose up --build            # real model calls
```

To run real builds locally, run `ant auth login` or set `ANTHROPIC_API_KEY`, and
use the default config (no `-c config/offline.yaml`).

## How it works

```mermaid
flowchart LR
    S[Episode scripts] --> I[Ingest agent]
    I -->|story bible| D[Scene designer]
    D --> R[Recall writer]
    R --> Dir[Director]
    Dir --> V{Validator + path simulator}
    V -- design errors --> D
    V -- recall errors --> R
    V -- too many attempts --> H[Human review]
    V -- ok --> J[LLM judge]
    J --> A[Art director + asset generators]
    H -- approved --> A
    A --> P[Packager]
    P --> G[(game.json + manifest + assets)]
    G --> W[Web runtime]
```

| Agent | Output | Notes |
| --- | --- | --- |
| Ingest | `StoryBible` | Characters with voice notes, secrets with `known_by` episode, locations, cliffhangers |
| Scene designer | Scenes per episode | 0 or 3 choices (open / guarded / bold), one memory and 1–2 flags per choice, endings |
| Recall writer | Beat variants | Memory-aware lines conditioned on flags; the witness rule is enforced |
| Director | Direction tags | Fixed enums: emotion, camera, music, SFX |
| Art director | Asset prompts | One reference per character, reused for every expression |
| Judge (small model) | Soft scores | Voice, recall quality, drama per scene |

Validation report for the reference game, *Pay by Friday* (2 episodes, 9 scenes,
7 choice scenes):

```
$ story2game validate examples/pay-by-friday/game.json
paths simulated   2,187 (2,187 distinct states)
choice scenes     7
stuck paths       0
avg recalls/path  5.89
endings:
  Truth together          23.9%     522  ##########
  The silent bride        25.9%     567  ##########
  Broken vows             50.2%   1,098  ####################
OK
```

The simulator merges paths that reach the same (trust, flags, memories) state, so it
stays exact and fast well beyond brute-force sizes.

More detail: [docs/architecture.md](docs/architecture.md) ·
[design doc](docs/design-doc.md) · [build plan](docs/build-plan.md).

## Data contracts

Everything flows through Pydantic v2 models in
[`src/story2game/schemas`](src/story2game/schemas). Print the JSON Schemas with
`story2game schema game|bible|manifest`.

```json
{"s": "vikram",
 "v": [{"if": {"f": "lied_vikram"},
        "t": "On Sunday you said you were just tired. You'd already read it, hadn't you?",
        "r": "m_lie"}],
 "t": "You've been avoiding me.", "emotion": "hurt", "cam": "dolly_in"}
```

Condition language: `{"f": flag}`, `{"rel": [char, min]}`, `{"any": [...]}`, `{"all": [...]}`.

## API

| Method | Path | Does |
| --- | --- | --- |
| `POST` | `/builds` | Upload one `.txt` script per episode (multipart `files`), start a build → `202` |
| `GET` | `/builds` | Recent builds |
| `GET` | `/builds/{id}` | Status, node timeline, errors, retries, links |
| `GET` | `/builds/{id}/report` | Validation, simulation and judge report |
| `POST` | `/builds/{id}/approve` | `{"approved": true, "note": "..."}` resumes a build waiting for review |
| `GET` | `/builds/{id}/game` | `game.json` + `manifest.json` + `report.json` + `assets/` as a zip |
| `GET` | `/builds/{id}/files/{path}` | Any output file, so the runtime can play a build directly |
| `GET` | `/healthz`, `/readyz` | Probes |

Interactive docs at `/docs`.

![Studio: build timeline with an automatic recall retry, and the ending report](docs/images/studio.png)

## Configuration

Layered YAML in [`config/`](config): `default.yaml`, then an overlay chosen by
`S2G_CONFIG` (`offline.yaml`, `production.yaml`), then environment variables
`S2G_<SECTION>__<KEY>`.

```yaml
llm:
  provider: anthropic          # anthropic | replay
  models: {strong: claude-opus-5-5, fast: claude-haiku-5-5}
pipeline:
  max_attempts: 3              # per owner, then human review
  require_approval: false
assets:
  image: placeholder           # placeholder | none | <your provider>
storage:
  backend: local               # local | memory
checkpointer:
  backend: memory              # memory | sqlite
```

### Adding a provider

```python
from story2game.assets.base import IMAGE_GENERATORS, ImageGenerator

@IMAGE_GENERATORS.register("my-image-api")
class MyImages(ImageGenerator):
    extension = "webp"
    def background(self, spec): ...
    def portrait(self, spec): ...   # spec.reference = the character's reference image
```

Then set `assets.image: my-image-api`. LLM providers (`LLM_PROVIDERS`), agents
(`AGENTS`) and storage backends (`STORAGE_BACKENDS`) work the same way.

## Project layout

```
src/story2game/
  schemas/        Pydantic contracts: bible, scene JSON, manifest, agent outputs, report
  engine/         Python interpreter (same semantics as runtime/engine.js) + headless traces
  validation/     hard checks (registered functions) + state-merging path simulator
  llm/            provider interface, Anthropic + replay providers, factory
  agents/         six agents + AgentFactory; prompts/ holds one system prompt per agent
  pipeline/       LangGraph state, nodes, graph, checkpointer factory, runner
  assets/         generator interfaces, placeholder SVG art + WAV audio, cached asset service
  storage/        local / in-memory backends
  api/            FastAPI app factory, build service, routes
  cli.py          validate · build · schema · serve
runtime/          static web runtime (engine, WebGL and 2D renderers, audio director) + studio page
art/              3D cast and locations of the reference game, modelled and path-traced by code
demo/             GitHub Pages demo: the runtime beside a live view of its memory
examples/         Pay by Friday: scripts, bible, game.json, replay fixtures, assets
tests/            unit, integration (graph + API), runtime parity (node --test)
```

## Development

```bash
make check       # ruff, mypy --strict, pytest, node parity tests
make cov         # coverage report
make fixtures    # regenerate replay fixtures + golden routes after changing the example
make example     # regenerate the example's assets and report
```

The JS runtime and the Python engine must agree: `tests/fixtures/golden_routes.json`
is generated by the Python engine and replayed line for line by
`tests/runtime/engine.test.mjs`.

## Roadmap

- Generate 3D stage art for new games (today it is made for the reference game only)
- Real image, voice (Hindi + English) and music generators behind the existing factories
- S3 storage backend and a queue-backed worker
- Live character chat bounded by the story bible

All demo stories are original. Licensed under [MIT](LICENSE).
