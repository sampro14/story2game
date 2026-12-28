"""Download the CC0 inputs: the MakeHuman base mesh, three HDR environments and two props."""

import base64
import re
import subprocess
import tarfile
from pathlib import Path

from paths import CACHE, HDRI, MODELS

GIT = ["git", "clone", "--depth", "1", "--filter=blob:none"]
SAMPLES = "https://github.com/KhronosGroup/glTF-Sample-Assets"
PROPS = ("ToyCar", "AntiqueCamera")


def clone(url: str, name: str, *extra: str) -> Path:
    target = CACHE / name
    if not target.exists():
        subprocess.run([*GIT, *extra, url, str(target)], check=True)
    return target


def main() -> None:
    for folder in (HDRI, MODELS):
        Path(folder).mkdir(parents=True, exist_ok=True)
    clone("https://github.com/makehumancommunity/makehuman", "makehuman")
    clone("https://github.com/makehumancommunity/mpfb2", "mpfb2")
    samples = clone(SAMPLES, "samples", "--sparse")
    for name in PROPS:
        blob = f"HEAD:Models/{name}/glTF-Binary/{name}.glb"
        data = subprocess.run(
            ["git", "-C", str(samples), "show", blob], check=True, capture_output=True
        ).stdout
        (Path(MODELS) / f"{name}.glb").write_bytes(data)
    subprocess.run(["npm", "pack", "@pmndrs/assets@1.7.0", "--silent"], cwd=CACHE, check=True)
    with tarfile.open(CACHE / "pmndrs-assets-1.7.0.tgz") as tar:
        for name in ("lobby", "night", "park"):
            source = tar.extractfile(f"package/hdri/{name}.exr.js").read().decode()
            encoded = re.search(r"base64,([A-Za-z0-9+/=]+)", source)[1]
            (Path(HDRI) / f"{name}.exr").write_bytes(base64.b64decode(encoded))


if __name__ == "__main__":
    main()
