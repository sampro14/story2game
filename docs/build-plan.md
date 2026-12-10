# Build plan

This is the step-by-step plan used to build story2game from the design doc
([design-doc.md](design-doc.md)). Each phase ends in something that runs and is
covered by tests, so the repo is always shippable.

| # | Phase | Output | Done when |
|---|---|---|---|
| 0 | Scaffold | `pyproject.toml` (uv), YAML config, structured logging, lint/type/test tooling | `make lint test` passes on an empty package |
| 1 | Data contracts | Pydantic v2 models: `StoryBible`, `Scene`, `Beat`, `Choice`, `Ending`, `Game`, `AssetManifest` | The hand-written *Pay by Friday* `game.json` parses |
| 2 | Engine + validator | Python interpreter (same semantics as the JS one), hard checks, state-merging path simulator, ending report | The example passes every hard check; simulator covers all 2,187 paths |
| 3 | Web runtime | `engine.js` (pure interpreter), `render2d.js`, `audio.js`, `main.js` | Example game plays in a browser; JS engine matches the Python engine on golden routes |
| 4 | LLM layer | `LLMProvider` interface, `AnthropicProvider` (structured output, retries, fallbacks), `ReplayProvider` (fixtures, offline), `LLMProviderFactory` | Providers are swappable from YAML only |
| 5 | Agents | Ingestion, scene designer, recall writer, director, art director, judge; `AgentFactory` registry; one prompt file per agent | Each agent returns a schema-valid object |
| 6 | Orchestration | LangGraph `StateGraph` with validator-in-the-loop, surgical retries, `human_review` interrupt, checkpointer factory | Replay build reproduces the example and auto-fixes the seeded witness bug |
| 7 | Assets + packaging | Asset generator factory (placeholder SVG art, procedural WAV audio, pluggable real providers), prompt-hash cache, storage factory, packager | A build produces `game.json`, `manifest.json`, `report.json` and `assets/` |
| 8 | Delivery | FastAPI app factory (`/builds` API), background build service, studio upload page, Typer CLI | Upload scripts in the browser, watch the build, play the game |
| 9 | Ops | Multi-stage Dockerfile, docker-compose, GitHub Actions CI, Makefile, pre-commit, docs | `docker compose up` serves the API and runtime; CI is green |

## Design patterns used

- **Factory + registry** for every swappable component: LLM providers, agents,
  asset generators, storage backends, checkpointers. New implementations
  register with a decorator and are selected by name from YAML.
- **App factory** (`create_app`) for FastAPI, so tests and production build the
  app from different settings.
- **Dependency injection through a `PipelineContext`**: graph nodes are closures
  over their dependencies, so the graph is testable without monkeypatching.
- **Strategy** for checks: each hard check is a small function registered in a
  check list; the validator runs them all and returns machine-readable issues.

## Not in v1

- three.js renderer (v2), live character chat (v2), S3 storage (v2).
- Real image, voice and music providers: the interfaces and factory slots exist;
  v1 ships deterministic placeholder generators so builds cost nothing offline.
