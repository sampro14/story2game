"""Assemble the static GitHub Pages demo: the runtime, the example game and demo/.

Usage: python scripts/build_demo.py [output dir]
"""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = (
    "index.html",
    "main.js",
    "engine.js",
    "audio.js",
    "render2d.js",
    "render3d.js",
    "styles.css",
)
EXAMPLE = Path("examples/pay-by-friday")


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "demo", out)
    (out / "play").mkdir()
    for name in RUNTIME:  # the studio page needs the API, so it stays out
        shutil.copy(ROOT / "runtime" / name, out / "play" / name)
    (out / EXAMPLE).mkdir(parents=True)
    for name in ("game.json", "manifest.json", "stage.json"):
        shutil.copy(ROOT / EXAMPLE / name, out / EXAMPLE / name)
    for folder in ("assets", "stage"):
        shutil.copytree(ROOT / EXAMPLE / folder, out / EXAMPLE / folder)
    shutil.copy(ROOT / "docs/images/gameplay.png", out / "preview.png")


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve()
    if target in (ROOT, *ROOT.parents):
        sys.exit(f"refusing to replace {target}")
    build(target)
    print(f"demo written to {target}")
