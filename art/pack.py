"""Finish the renders for the web: bloom, WebP, eyelid crops and stage.json."""

import glob, json, os, sys
import numpy as np
from PIL import Image, ImageFilter
from paths import OUT as SRC

DST = sys.argv[1]
LIGHT = {"courtyard": "day", "garage": "warm", "terrace": "night", "arjun_room": "night"}
FX = {
    "kavya_room": (["dust"], 0.3),
    "lawn": (["fireflies"], 0.35),
    "corridor": (["dust"], 0.06),
    "terrace": (["fireflies"], 0.3),
    "stage": (["petals"], 0.3),
    "courtyard": (["petals"], 0),
    "garage": (["dust"], 0.35),
    "arjun_room": (["dust"], 0.3),
    "mandap": (["embers", "petals"], 0.6),
}
os.makedirs(DST + "/stage/bg", exist_ok=True)
os.makedirs(DST + "/stage/cast", exist_ok=True)


def bloom(im, amt=0.55):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    lum = a.max(2, keepdims=True)
    hot = a * np.clip((lum - 0.80) / 0.20, 0, 1) ** 1.5
    w = im.width
    out = np.zeros_like(a)
    for r, k in ((0.006, 0.5), (0.018, 0.35), (0.055, 0.4)):
        ch = [
            np.asarray(
                Image.fromarray((hot[..., c] * 255).astype(np.uint8)).filter(
                    ImageFilter.GaussianBlur(w * r)
                ),
                np.float32,
            )
            / 255
            for c in range(3)
        ]
        out += np.stack(ch, 2) * k
    out *= np.array([1.08, 0.92, 0.72])
    return Image.fromarray(
        (np.clip(1 - (1 - a) * (1 - np.clip(out * amt * 2, 0, 0.92)), 0, 1) * 255).astype(np.uint8)
    )


worlds = {}
cast = {}
for f in sorted(glob.glob(SRC + "/bg/*.png")):
    n = os.path.basename(f)[:-4]
    if n.endswith("_depth") or not os.path.exists(f"{SRC}/bg/{n}_depth.png"):
        continue
    bloom(Image.open(f), 0.30 if n == "courtyard" else 0.55).save(
        f"{DST}/stage/bg/{n}.webp", quality=86, method=6
    )
    d = np.asarray(Image.open(f"{SRC}/bg/{n}_depth.png").convert("L"), np.float32)
    lo, hi = np.percentile(d, 1), np.percentile(d, 99.5)
    d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)
    im = (
        Image.fromarray((d * 255).astype(np.uint8))
        .filter(ImageFilter.MaxFilter(5))
        .filter(ImageFilter.GaussianBlur(2.2))
    )
    im.save(f"{DST}/stage/bg/{n}_depth.webp", quality=80, method=6)
    worlds[n] = dict(
        file=f"stage/bg/{n}.webp",
        depth=f"stage/bg/{n}_depth.webp",
        light=LIGHT.get(n, "warm"),
        particles=FX[n][0],
        flicker=FX[n][1],
    )
for f in sorted(glob.glob(SRC + "/char/*.png")):
    n = os.path.basename(f)[:-4]
    if n.endswith("_blink"):
        continue
    im = Image.open(f).convert("RGBA")
    im.save(f"{DST}/stage/cast/{n}.webp", quality=88, method=6, alpha_quality=92)
    c, e, l = n.split("_")
    q = dict(file=f"stage/cast/{n}.webp")
    b = f"{SRC}/char/{n}_blink.png"
    if os.path.exists(b):
        bi = Image.open(b).convert("RGBA")
        bb = bi.getchannel("A").getbbox()
        cr = bi.crop(bb)
        m = np.zeros((cr.height, cr.width), np.float32)
        y, x = np.mgrid[0 : cr.height, 0 : cr.width]
        ex = np.minimum(
            np.minimum(x, cr.width - 1 - x) / (cr.width * 0.09),
            np.minimum(y, cr.height - 1 - y) / (cr.height * 0.2),
        )
        al = np.asarray(cr.getchannel("A"), np.float32) * np.clip(ex, 0, 1)
        cr.putalpha(Image.fromarray(al.astype(np.uint8)))
        cr.save(f"{DST}/stage/cast/{n}_blink.webp", quality=86, method=6)
        q["blink"] = dict(
            file=f"stage/cast/{n}_blink.webp",
            at=[
                round(bb[0] / im.width, 4),
                round(bb[1] / im.height, 4),
                round(cr.width / im.width, 4),
            ],
        )
    cast[f"{c}:{e}:{l}"] = q
json.dump(
    dict(opening="stage" if "stage" in worlds else None, worlds=worlds, cast=cast),
    open(DST + "/stage.json", "w"),
    indent=1,
)
print(len(worlds), "worlds", len(cast), "faces")
