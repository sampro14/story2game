"""Derive replay fixtures (recorded agent outputs) from the reference game.

The replay provider answers each agent call from these files, so the whole
pipeline runs offline and reproduces ``examples/pay-by-friday/game.json``.
One fixture is deliberately wrong: the first recall pass for ``e2s1`` makes
Kavya recall a lie she never witnessed (the design doc's Step 4). The
validator catches it and the graph routes only that scene back to the recall
writer, which then returns the corrected ``recall.e2s1.json``.

    uv run python scripts/make_fixtures.py
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "pay-by-friday"
OUT = EXAMPLE / "fixtures"
DIRECTION_KEYS = ("emotion", "cam", "sfx", "music")

ART = {
    "style": "painted 2.5D illustration, warm Indian wedding palette, soft rim light, 9:16",
    "characters": [
        {
            "id": "kavya",
            "look": "28, long hair in loose waves, bindi, gold jhumka earrings, maroon lehenga",
            "palette": ["#c68a5e", "#1d1412", "#9e1f4f", "#f4a340"],
        },
        {
            "id": "vikram",
            "look": "30, short neat hair, clean-shaven, navy sherwani with gold buttons",
            "palette": ["#b97a52", "#151010", "#1f3a6b", "#d9c26a"],
        },
        {
            "id": "arjun",
            "look": "27, short messy hair, stubble, round glasses, olive kurta",
            "palette": ["#a8714a", "#2b1b16", "#4d5b2f", "#62c98a"],
        },
        {
            "id": "rohan",
            "look": "55, grey hair, neat grey beard, charcoal bandhgala",
            "palette": ["#9c6440", "#8b8580", "#3d3d46", "#c0c4d6"],
        },
    ],
    "backgrounds": [
        {
            "id": "kavya_room",
            "prompt": "bride's room in a farmhouse at night, mirror, warm lamps, bangles",
            "palette": ["#3a1a2a", "#7a3a4a", "#3b2418"],
        },
        {
            "id": "lawn",
            "prompt": "party lawn at night with fairy lights, bar and untouched buffet",
            "palette": ["#120c24", "#3a2050", "#1e2a1a"],
        },
        {
            "id": "corridor",
            "prompt": "farmhouse corridor at night, sconces, family portraits",
            "palette": ["#2a1520", "#5a2a35", "#3a1a1a"],
        },
        {
            "id": "terrace",
            "prompt": "rooftop terrace at night, marigold strings, city lights",
            "palette": ["#0e0b22", "#3b1f4a", "#2a1f1f"],
        },
        {
            "id": "stage",
            "prompt": "engagement stage at night with flower backdrop and spotlights, fairy lights",
            "palette": ["#1a0d1f", "#6b2f3f", "#2b1a17"],
        },
        {
            "id": "courtyard",
            "prompt": "sunny haldi courtyard covered in turmeric and marigold garlands, day",
            "palette": ["#f6c453", "#f08a24", "#c4772a"],
        },
        {
            "id": "garage",
            "prompt": "dim garage, vintage car, tool bench, single bulb",
            "palette": ["#141418", "#2c2c34", "#1a1a1a"],
        },
        {
            "id": "arjun_room",
            "prompt": "messy bedroom at night, window, old letters across the bed",
            "palette": ["#101526", "#2c2f4a", "#2a1f1a"],
        },
        {
            "id": "mandap",
            "prompt": "wedding mandap at dusk, marigold arches, sacred fire",
            "palette": ["#3a1530", "#b0463a", "#4a2418"],
        },
    ],
    "audio": [
        {"id": "amb_party", "prompt": "wedding crowd, distant dhol, clinking glasses"},
        {"id": "amb_party_far", "prompt": "muffled party through walls, quiet corridor"},
        {"id": "amb_night", "prompt": "night city hum, crickets, faint music far away"},
        {"id": "amb_haldi", "prompt": "daytime courtyard, laughter, women singing"},
        {"id": "amb_garage", "prompt": "empty garage, buzzing bulb, dripping tap"},
        {"id": "amb_wedding", "prompt": "large wedding, shehnai, crowd murmur, crackling fire"},
    ],
}

JUDGE = {
    1: [
        ("e1s1", 5, 3, 4, "ok"),
        ("e1s2", 4, 3, 5, "ok"),
        ("e1s3", 5, 3, 5, "ok"),
        ("e1s4", 5, 5, 4, "Arjun's callback lands; keep it."),
        ("e1s5", 4, 4, 5, "ok"),
    ],
    2: [
        ("e2s1", 5, 4, 4, "ok"),
        ("e2s2", 5, 5, 5, "Strongest scene: three distinct callbacks."),
        ("e2s3", 4, 4, 5, "ok"),
        ("e2s4", 4, 5, 4, "Finale could use one more Kavya beat."),
    ],
}


def strip_direction(beat: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in beat.items() if k not in DIRECTION_KEYS}


def design_beat(beat: dict[str, Any]) -> dict[str, Any] | None:
    """What the scene designer writes: defaults only, no variants, no direction."""
    if "t" not in beat:
        return None
    return {k: v for k, v in strip_direction(beat).items() if k != "v"}


def write(name: str, value: Any) -> None:
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n")


def main() -> None:
    game = json.loads((EXAMPLE / "game.json").read_text())
    bible = json.loads((EXAMPLE / "story_bible.json").read_text())
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()

    write("ingest.json", bible)
    final_ep = max(e["n"] for e in bible["episodes"])
    for ep in sorted({s["ep"] for s in game["scenes"]}):
        scenes = []
        for scene in (s for s in game["scenes"] if s["ep"] == ep):
            s = copy.deepcopy(scene)
            s["beats"] = [b for b in map(design_beat, s["beats"]) if b is not None]
            for choice in s.get("choices", []):
                choice["reply"] = [strip_direction(b) for b in choice.get("reply", [])]
            scenes.append(s)
        write(
            f"design.ep{ep}.json",
            {"scenes": scenes, "endings": game["endings"] if ep == final_ep else []},
        )

        tags = []
        for scene in (s for s in game["scenes"] if s["ep"] == ep):
            refs = [(f"{scene['id']}.b{i}", b) for i, b in enumerate(scene["beats"])]
            for k, choice in enumerate(scene.get("choices", [])):
                refs += [(f"{scene['id']}.c{k}.r{j}", b) for j, b in enumerate(choice["reply"])]
            for ref, beat in refs:
                tag = {k: beat[k] for k in DIRECTION_KEYS if k in beat}
                if tag:
                    tags.append({"line": ref, **tag})
        write(f"direct.ep{ep}.json", {"tags": tags})
        write(
            f"judge.ep{ep}.json",
            {
                "scores": [
                    {"scene": sid, "voice": v, "recall": r, "drama": d, "notes": n}
                    for sid, v, r, d, n in JUDGE[ep]
                ]
            },
        )

    for scene in game["scenes"][1:]:
        beats = [strip_direction(b) for b in scene["beats"]]
        write(f"recall.{scene['id']}.json", {"scene": scene["id"], "beats": beats})
        if scene["id"] == "e2s1":
            buggy = copy.deepcopy(beats)
            buggy[1]["v"].insert(
                0, {"if": {"f": "lied_vikram"}, "t": "Why did you lie to Vikram?", "r": "m_lie"}
            )
            write("recall.e2s1@1.json", {"scene": "e2s1", "beats": buggy})

    write("art.json", ART)
    print(f"wrote {len(list(OUT.glob('*.json')))} fixtures to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
