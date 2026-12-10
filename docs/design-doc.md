# Story-to-Game Pipeline: Design Doc and Build Walkthrough

Dec 10, 2026 · @SAMEER · Status: draft v1

## Summary

**What it does:** takes a microdrama script (episodes of a vertical-video series) and produces a playable web game where the viewer plays a side character, makes choices, and the show's characters **remember those choices** across episodes.

**Why it matters:** microdrama platforms need daily engagement between episodes. A game per episode, generated automatically from the script, turns viewers into players at near-zero marginal cost per title.

**How it works:** a LangGraph pipeline of specialised agents turns the script into one **scene JSON** file plus an **asset manifest**. A fixed web runtime plays any scene JSON. The agents never write game code; they write data the engine understands. That makes outputs testable, cheap to regenerate and safe.

**Reference build:** "Pay by Friday", a 2-episode, 9-scene, 3-ending game, used as the worked example throughout this doc.

## Goals and non-goals

**Goals for v1**

- Script in, playable game out, in under 10 minutes and under $1 of model cost per episode.
- Characters stay in voice, match the canon story and never spoil future episodes.
- Every generated game passes automated checks: every path reaches an ending, no dead ends, every recall line points to a real memory.
- 2.5D presentation: painted backgrounds, character portraits with expressions, voice lines, music and sound effects.

**Goals for v2**

- Stylised 3D characters in three.js with lip sync and camera direction.
- Live chat with characters (LLM at runtime), bounded by the story bible.

**Non-goals**

- Free-roam 3D games, multiplayer, or open-ended worlds.
- Generating game code per title. The engine is written once by hand.
- Using a real platform's copyrighted shows. All demos use original stories.

## Architecture

Two halves: an **offline build pipeline** (Python, LangGraph, FastAPI) and an **online runtime** (static web page).

```
SCRIPT (episodes as text)
   |
[1] Ingestion agent  ---->  story_bible.json
   |
[2] Scene designer agent  ---->  scenes (beats, choices, effects, memories)
   |
[3] Recall writer agent  ---->  memory-aware line variants
   |
[4] Direction agent  ---->  camera, emotion, sfx, music tags per beat
   |
[5] Validator (code, not LLM)  --fail-->  back to [2] or [3] with errors
   |
[6] Art director agent  ---->  asset_manifest.json  ---->  asset generators
   |
[7] Packager  ---->  game.json + assets/  ---->  RUNTIME (web)
```

**Key design decisions**

1. **Data, not code.** Agents output JSON validated against Pydantic schemas. The runtime is deterministic and hand-written.
2. **Pre-generate, don't improvise.** Memory-aware lines are written at build time as variants with conditions. At runtime the engine picks the first variant whose condition is true. No LLM call per player, so cost per player is zero and nothing can go off-script.
3. **Validator in the loop.** A code validator (graph checks, schema checks, reference checks) gates every build and feeds errors back to the agent that caused them.
4. **Knowledge cut-off per episode.** The story bible records what each character knows at each episode, which is how spoilers are prevented.

## Tech stack

| Layer | Choice | Why |
| --- | --- | --- |
| Orchestration | LangGraph | Typed state, conditional edges, retry loops, checkpoints |
| Models | Strong model for design and writing, small model for validation fixes | Quality where it matters, cost control elsewhere |
| Schemas | Pydantic v2 | Structured output plus validation in one place |
| API | FastAPI | Job submit, status, download |
| Storage | Local folder in v1, S3 in v2 | Game files are static |
| Runtime | Vanilla JS + SVG/Canvas (v1), three.js (v2) | Runs anywhere, no install |
| Audio | Howler.js | Ambience, music, SFX, ducking under voice |
| Voice | A TTS provider with Hindi and English voices | Lines are generated once at build time |
| 3D (v2) | Image-to-3D tool for characters, Mixamo-style animations, TalkingHead-style lip sync | Cartoon 3D in the browser |
| Testing | pytest + headless playthroughs (jsdom or Playwright) | Prove every path works |

## Data contracts

Everything flows through three files. Get these right first; the agents and runtime are built around them.

### 1. Story bible

```json
{
  "title": "Pay by Friday",
  "player": {"id": "you", "name": "Ananya", "role": "bride's younger sister"},
  "characters": [
    {"id": "kavya", "name": "Kavya", "role": "bride, elder sister",
     "voice": "warm, teasing, trusts easily", "start_trust": 60},
    {"id": "vikram", "name": "Vikram", "role": "groom",
     "voice": "charming, guarded, short sentences when cornered", "start_trust": 40}
  ],
  "secrets": [
    {"id": "father_fraud", "text": "Vikram's late father signed off a fraudulent land deal.",
     "known_by": {"vikram": 1, "arjun": 2}, "revealed_to_player": 2}
  ],
  "episodes": [
    {"n": 1, "title": "The Ring Ceremony",
     "events": ["engagement party", "blackmail note found", "wedding moved to Friday"],
     "cliffhanger": "The wedding is this Friday, the same day as the blackmail deadline."}
  ]
}
```

`known_by` maps a character to the first episode in which they know the secret. The validator uses it to block spoilers.

### 2. Scene JSON (what the runtime plays)

```json
{
  "id": "e1s3", "ep": 1, "bg": "corridor", "place": "Corridor · 10:08 pm",
  "cast": ["vikram"],
  "beats": [
    {"s": "vikram",
     "v": [{"if": {"f": "has_note"},
            "t": "My jacket feels lighter, somehow. Did anything fall out?"}],
     "t": "Found my phone? Thank you, Ananya.",
     "emotion": "suspicious", "cam": "closeup"}
  ],
  "choices": [
    {"t": "Who is R, Vikram?",
     "fx": {"vikram": -5},
     "set": ["confronted"],
     "mem": {"id": "m_confront", "who": ["vikram", "arjun"],
             "t": "You confronted Vikram about R on his engagement night."},
     "reply": [{"s": "vikram", "t": "Not tonight. Please.", "emotion": "pained"}]}
  ]
}
```

**Field meanings**

- `beats`: lines in order. `s` is the speaker (`narr`, `phone` or a character id).
- `v`: variants. The first one whose `if` is true is shown. `t` beside it is the default. A beat with no matching variant and no default is skipped.
- `r` on a variant: the memory id it recalls. The runtime shows "Kavya remembers: ..." and counts it.
- `fx`: trust changes, clamped to 0–100. `set`: story flags. `mem`: the memory written, and which characters witnessed it.

**Condition language** (keep it tiny so agents can't get it wrong):

```
{"f": "flag"}                  flag is set
{"rel": ["kavya", 50]}          kavya trust >= 50
{"any": [cond, cond]}           OR
{"all": [cond, cond]}           AND
```

**Endings** are a list checked in order; the first whose condition passes wins, and the last has no condition so it always matches.

### 3. Memory model

| Layer | Where it lives | Example |
| --- | --- | --- |
| Episodic | `state.mem[]` records with `who` witnesses | "You lied to Vikram about the note" |
| Flags | `state.flags` | `lied_vikram: true` |
| Relationship | `state.rel` | `vikram: 45` |
| Canon knowledge | story bible `known_by` | Arjun learns the secret in episode 2 |

A character can only recall a memory it witnessed (`who` includes it). The validator enforces this.

### 4. Asset manifest

```json
{
  "backgrounds": [{"id": "corridor", "prompt": "painted wedding farmhouse corridor at night, warm sconces, maroon carpet, 9:16", "file": "bg/corridor.webp"}],
  "portraits": [{"char": "vikram", "emotion": "suspicious", "ref": "char/vikram_ref.png", "file": "char/vikram_suspicious.webp"}],
  "voice": [{"line_id": "e1s3.b0.v0", "char": "vikram", "text": "My jacket feels lighter...", "file": "vo/e1s3_b0_v0.mp3"}],
  "audio": [{"id": "amb_party", "kind": "ambience", "prompt": "wedding crowd, distant dhol", "file": "sfx/amb_party.mp3"}]
}
```

Every line variant gets a stable `line_id` so voice files map 1:1 to text.

## Agents

### 1. Ingestion agent

- **Input:** raw episode scripts.
- **Output:** `StoryBible`.
- **Job:** extract characters, voice notes, relationships, secrets with `known_by` episode, key events and cliffhangers.
- **Prompt core:** "Extract only what the script states. For each secret, record the first episode each character knows it. Do not invent backstory."
- **Check:** every character in events exists in `characters`.

### 2. Scene designer agent

- **Input:** story bible + one episode.
- **Output:** 3–5 `Scene` objects for that episode.
- **Rules given to the model:**
  - The player is a side character; canon events still happen.
  - Each scene has exactly 3 choices with distinct intents: open, guarded, bold.
  - Each choice writes one memory and sets one or two flags.
  - Trust effects between −15 and +15.
  - Episode ends on the canon cliffhanger.
- **Why per episode:** keeps context small and lets episode 2 read episode 1's flags and memories as inputs.

### 3. Recall writer agent

- **Input:** a later scene + all memories and flags from earlier episodes + the bible's voice notes.
- **Output:** variant lines (`v`) with conditions and `r` recall ids.
- **Rules:** only recall memories the speaker witnessed; one variant per meaningful earlier choice; keep the speaker's voice; never reveal a secret before its `known_by` episode.

### 4. Direction agent

- **Input:** finished scenes.
- **Output:** `emotion`, `cam`, `sfx`, `music` tags per beat.
- **Vocabulary is fixed** (enums in the schema), for example `cam: wide | two_shot | closeup | dolly_in`, so the runtime always knows how to play it.

### 5. Validator (code)

Runs after every agent and returns a list of machine-readable errors. See the Validation section.

### 6. Art director agent

- **Input:** bible + directed scenes.
- **Output:** asset manifest with prompts, then calls the image, voice and audio generators.
- **Consistency trick:** generate one reference image per character first, then every expression and pose uses it as the reference.

## Orchestration (LangGraph)

```python
from typing import TypedDict
from langgraph.graph import StateGraph, END

class BuildState(TypedDict):
    scripts: list[str]
    bible: dict | None
    scenes: list[dict]
    errors: list[dict]
    attempts: dict[str, int]
    manifest: dict | None

def route_after_validate(s: BuildState) -> str:
    if not s["errors"]:
        return "art"
    owner = s["errors"][0]["owner"]          # "design" or "recall"
    if s["attempts"].get(owner, 0) >= 3:
        return "human_review"
    return owner

g = StateGraph(BuildState)
g.add_node("ingest", ingest_node)
g.add_node("design", design_node)
g.add_node("recall", recall_node)
g.add_node("direct", direct_node)
g.add_node("validate", validate_node)
g.add_node("art", art_node)
g.add_node("package", package_node)
g.add_node("human_review", human_review_node)

g.set_entry_point("ingest")
g.add_edge("ingest", "design")
g.add_edge("design", "recall")
g.add_edge("recall", "direct")
g.add_edge("direct", "validate")
g.add_conditional_edges("validate", route_after_validate,
    {"art": "art", "design": "design", "recall": "recall", "human_review": "human_review"})
g.add_edge("art", "package")
g.add_edge("package", END)
app = g.compile(checkpointer=checkpointer)
```

**Notes**

- Each node calls the model with structured output bound to its Pydantic schema.
- On retry, the node receives only its own errors plus the failing objects, not the whole game, to keep fixes surgical.
- The checkpointer lets you resume a failed build and inspect state at each step, which is useful in demos.

## Runtime engine

The runtime is one static page plus `game.json` and an `assets/` folder.

**Modules**

1. **Loader:** fetches `game.json` and the asset manifest, preloads the next scene's assets.
2. **Interpreter:** walks beats, resolves variants, shows choices, applies effects. About 60 lines of logic.
3. **Memory store:** `rel`, `flags`, `mem`, `recalls`. Saved to local storage between episodes.
4. **Renderer:** v1 draws backgrounds and portraits; v2 swaps in a three.js stage with the same interface (`showBeat(beat)`, `showChoices(list)`).
5. **Audio director:** plays ambience per scene, music per mood, SFX per tag, ducks ambience while voice plays.
6. **Ending selector:** first ending whose condition passes.

**Core interpreter (the whole trick)**

```javascript
const test = c => !c ? true
  : c.f ? !!st.flags[c.f]
  : c.rel ? st.rel[c.rel[0]] >= c.rel[1]
  : c.any ? c.any.some(test)
  : c.all ? c.all.every(test) : true;

const resolve = b => {
  if (b.v) for (const x of b.v) if (test(x.if)) return {...b, t: x.t, r: x.r};
  return b.t ? b : null;          // null = skip this beat
};
```

**Rendering upgrade path**

| Level | Characters | Scenes | Effort |
| --- | --- | --- | --- |
| v0 (done) | Drawn SVG busts | SVG backdrops | Built |
| v1 2.5D | AI portraits, 4–6 expressions each | AI-painted backgrounds with parallax | About 1 week |
| v2 3D | Rigged cartoon 3D models, idle and talk animations, lip sync | Simple 3D sets plus painted sky domes, camera moves, bloom | About 3–4 weeks |

## Validation and evals

**Hard checks (code, block the build)**

1. Schema: every object parses into its Pydantic model.
2. References: every speaker, `fx` key and `who` id exists; every `r` points to a memory written earlier in the timeline.
3. Witness rule: a speaker only recalls memories whose `who` includes them.
4. Reachability: simulate every choice path (3 choices × 7 scenes is 2,187 paths, fine to brute force) and confirm every path reaches an ending and no scene is stuck.
5. Ending coverage: every ending is reachable by at least one path.
6. Spoilers: no line in episode N mentions a secret the speaker learns after N.

**Soft checks (LLM judge, scored, reported)**

- Voice consistency per character (1–5).
- Recall quality: does the line clearly reference the memory?
- Drama: does each scene end with tension?

**Path simulator (sketch)**

```python
def all_paths(game):
    results = []
    def walk(state, scene_idx, picks):
        scene = game.scenes[scene_idx]
        if scene.type == "ending":
            results.append((picks, pick_ending(game, state)))
            return
        if not scene.choices:
            return walk(state, scene_idx + 1, picks)
        for k, ch in enumerate(scene.choices):
            walk(apply(state, ch), scene_idx + 1, picks + [k])
    walk(initial_state(game), 0, [])
    return results
```

Report: paths simulated, ending distribution, average recalls per path. Aim for no ending under 10% or over 60% of paths.

## API

| Method | Path | Does |
| --- | --- | --- |
| POST | `/builds` | Upload scripts, start a build, returns `build_id` |
| GET | `/builds/{id}` | Status, current node, errors |
| GET | `/builds/{id}/report` | Validation and eval report |
| GET | `/builds/{id}/game` | Download `game.json` and assets as a zip |
| POST | `/builds/{id}/approve` | Human approves after review |

Builds run in a background worker; the API only reads state from the checkpointer.

## Repo structure

```
story2game/
  pipeline/
    schemas.py          # Pydantic: StoryBible, Scene, Beat, Choice, Ending, Manifest
    agents/
      ingest.py
      design.py
      recall.py
      direct.py
      art.py
    validate.py         # hard checks + path simulator
    judge.py            # soft checks with an LLM judge
    graph.py            # LangGraph wiring
    prompts/            # one prompt file per agent
  api/
    main.py             # FastAPI
  runtime/
    index.html
    engine.js           # interpreter + memory store
    render2d.js         # v1 renderer
    render3d.js         # v2 renderer (three.js)
    audio.js
  examples/
    pay-by-friday/      # scripts, expected bible, game.json
  tests/
    test_schemas.py
    test_validate.py
    test_paths.py
  README.md             # demo GIF, architecture, how to run
```

## Cost and performance (estimates)

These are planning estimates for a 2-episode game; measure and replace them with real numbers once it runs.

| Step | Calls | Notes |
| --- | --- | --- |
| Ingestion | 1 per episode | Largest input, structured output |
| Scene design | 1 per episode | Plus up to 3 retries |
| Recall writing | 1 per scene in episode 2+ | Small context |
| Direction | 1 per episode | Enum tags only |
| Judge | 1 per scene | Cheap model |
| Assets | About 8 backgrounds, 3 characters × 5 expressions, about 60 voice lines | The real cost driver; cache by prompt hash |

Runtime cost per player in v1 is zero model calls, because all lines are pre-generated.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Characters drift out of voice | Voice notes in the bible, judge score, retries on low scores |
| Spoilers | `known_by` in the bible plus the spoiler check |
| Inconsistent character art | One reference image per character, reused for every expression |
| Branch explosion | Choices change flags and trust, not scene order; scenes stay linear, only lines and endings branch |
| Copyright | Original stories only in public demos |
| Model returns invalid JSON | Structured output plus schema validation plus retry with errors |

## Build plan (3 weeks)

**Week 1: contracts and engine**

1. Write `schemas.py` from the data contracts above.
2. Hand-write `examples/pay-by-friday/game.json` (copy it from the existing demo).
3. Extract `engine.js` from the demo; load `game.json` instead of inline data.
4. Write `validate.py` and the path simulator; make the hand-written game pass.

**Week 2: agents**

5. Ingestion agent; compare its bible to a hand-written expected bible.
6. Scene designer agent for episode 1; pass validation.
7. Recall writer for episode 2; pass the witness and spoiler checks.
8. Direction agent; wire everything in LangGraph with the retry loop.

**Week 3: polish and ship**

9. Art director agent: backgrounds, portraits and voice for one episode.
10. Audio director in the runtime.
11. FastAPI endpoints and a simple upload page.
12. README with a demo GIF, architecture diagram and eval report. Deploy the runtime as a static site.

## Example walkthrough: "Pay by Friday"

This follows one input all the way to a played game.

### Step 1. Input script (episode 1, excerpt)

```
EP 1 — THE RING CEREMONY
INT. MALHOTRA FARMHOUSE — NIGHT
Kavya (28) asks her sister Ananya if she is rushing into marriage with Vikram.
Vikram sends Ananya to fetch his phone from his jacket. A note falls out:
"Pay by Friday, or Kavya learns who your father really was. — R"
Vikram finds Ananya in the corridor. Later, his brother Arjun finds her on the terrace.
On stage, Kavya and Vikram announce the wedding is this Friday.
```

### Step 2. Ingestion output (excerpt)

```json
{"characters": [
   {"id": "kavya", "voice": "warm, teasing", "start_trust": 60},
   {"id": "vikram", "voice": "charming, guarded", "start_trust": 40},
   {"id": "arjun", "voice": "dry humour, observant", "start_trust": 40}],
 "secrets": [{"id": "blackmail", "known_by": {"vikram": 1, "you": 1, "arjun": 2}}],
 "episodes": [{"n": 1, "cliffhanger": "Wedding moved to Friday, the blackmail deadline."}]}
```

### Step 3. Scene designer output for the corridor scene

The designer turns "Vikram finds Ananya in the corridor" into one scene with three choices:

| Choice | Intent | Effects | Memory written |
| --- | --- | --- | --- |
| "Who is R, Vikram?" | Bold | vikram −5, flag `confronted` | m\_confront, witnessed by Vikram and Arjun |
| "Just tired. Long day." | Guarded | vikram +5, flag `lied_vikram` | m\_lie, witnessed by Vikram |
| Say nothing | Open-ended | flag `silent` | m\_silent, witnessed by Vikram |

Arjun is a witness to the confrontation because the designer placed him nearby; that's what later lets him recall it on the terrace.

### Step 4. Validator catches a bug

Suppose the recall writer first produced this line for Kavya in episode 2:

```json
{"s": "kavya", "v": [{"if": {"f": "lied_vikram"}, "t": "Why did you lie to Vikram?", "r": "m_lie"}]}
```

The validator returns:

```json
{"owner": "recall", "scene": "e2s1", "code": "WITNESS",
 "msg": "kavya recalls m_lie but m_lie.who = ['vikram']"}
```

The graph routes back to the recall writer with just that error. The fix moves the recall to Vikram's scene in episode 2:

```json
{"s": "vikram", "v": [{"if": {"f": "lied_vikram"},
  "t": "On Sunday you said you were just tired. You'd already read it, hadn't you?",
  "r": "m_lie"}]}
```

This is the best interview story in the project: the system catches its own continuity errors.

### Step 5. Direction tags

```json
{"s": "vikram", "emotion": "hurt", "cam": "dolly_in", "music": "tension_low", "sfx": null}
{"s": "phone", "emotion": null, "cam": "closeup", "music": "sting_reveal", "sfx": "phone_buzz"}
```

### Step 6. Path simulation report

Real results from simulating the reference build: 7 choice scenes, 2,187 paths, none stuck, all 3 endings reachable, 3.9 memories recalled per path on average. Ending split: **The silent bride 63%** (1,377 paths), Truth together 18.5% (405), Broken vows 18.5% (405).

That's a real finding: "The silent bride" is above the 60% guideline because its condition fires on any of three flags (`paid`, `hid_kavya`, `plan_pay`). The fix is to require two of them, or to move `plan_pay` into "Broken vows". This is exactly the kind of tuning the report exists for. Four spot-check routes:

| Route | Ending | Memories recalled |
| --- | --- | --- |
| Support Kavya, photograph note, confront, tell Arjun, expose Rohan | Truth together | 5 |
| Doubt Kavya, ignore note, stay silent, ask about father, pay | The silent bride | 3 |
| Joke, take note, lie, deflect, hide from Kavya | The silent bride | 4 |
| Support, take note, lie, ask about father, postpone | Broken vows | 4 |

### Step 7. A played trace

```
scene e1s3  pick 0 "Who is R?"      rel.vikram 40 -> 35   +flag confronted   +mem m_confront
scene e1s4  beat 1 recalls m_confront (Arjun: "Who is R? Bold opening line")
scene e1s4  pick 0 "Tell Arjun"     rel.arjun 40 -> 55    +flag told_arjun
...
scene e2s3  beat 0 recalls m_confront (Vikram: "Nobody has ever been that straight with me")
ending      truth (vikram_confess + plan_expose + kavya >= 50)
```

