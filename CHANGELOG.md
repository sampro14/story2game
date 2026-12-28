# Changelog

## Unreleased

- Playable GitHub Pages demo with a live view of each character's memory and the endings still reachable
- Runtime announces each step as an `s2g` window event
- Fixed: focusing a choice could scroll the scene sideways
- Fixed: a sound fade could throw and leave a scene without ambience or music

## 0.1.0 (2026-12-10)

First release.

- Pydantic data contracts for the story bible, scene JSON and asset manifest
- Validator: references, witness rule, spoilers, design rules and a state-merging path simulator
- LangGraph pipeline with six agents, surgical retries and a human-review interrupt
- Anthropic provider with structured output; replay provider for offline runs
- Placeholder art and audio generators, content-hash asset cache, local storage
- FastAPI build service, studio page and CLI
- Static web runtime with save/continue between episodes, parity-tested against the Python engine
- Docker image, docker compose, GitHub Actions CI
