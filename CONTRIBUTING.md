# Contributing

1. `make install` (uv + pre-commit hooks).
2. Make the change with tests. Run `make check` (ruff, mypy --strict, pytest, node parity tests).
3. If you changed the example game or engine semantics, run `make fixtures` and commit the regenerated files.
4. Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `chore:` …).

## Adding a component

Every swappable part is a registry plus a factory. Register the implementation with a
decorator, import it from the factory module, and select it by name in YAML:

| Kind | Registry | Config key |
| --- | --- | --- |
| LLM provider | `story2game.llm.base.LLM_PROVIDERS` | `llm.provider` |
| Agent | `story2game.agents.base.AGENTS` | (built by `AgentFactory`) |
| Image / audio / voice generator | `story2game.assets.base.*_GENERATORS` | `assets.image` / `assets.audio` / `assets.voice` |
| Storage | `story2game.storage.backends.STORAGE_BACKENDS` | `storage.backend` |

## Adding a hard check

Add a function decorated with `@check` in `src/story2game/validation/checks.py`. It
receives a `CheckContext` and yields `Issue`s with the `owner` that must fix them.
