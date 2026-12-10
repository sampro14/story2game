"""Deterministic SVG art: painted-style backgrounds and expression portraits.

No model call and no cost, but consistent: every portrait of a character is
drawn from the same look and palette, the way a real image model would use a
reference image. Scenery details are chosen from keywords in the prompt.
"""

from __future__ import annotations

import hashlib
import random
from xml.sax.saxutils import escape

from story2game.assets.base import IMAGE_GENERATORS, BackgroundSpec, ImageGenerator, PortraitSpec

SKIN_TONES = ["#8d5a3b", "#a8714a", "#c68a5e", "#b97a52", "#9c6440"]
HAIR = ["#1d1412", "#2b1b16", "#3a2418", "#151010"]
OUTFITS = ["#7a1f3d", "#1f3a6b", "#2f5d50", "#5b2c6f", "#8a4b12", "#3d3d46"]
ACCENTS = ["#f4a340", "#e0457b", "#d9c26a", "#62c98a", "#c0c4d6"]


def _rng(*parts: str) -> random.Random:
    seed = int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:12], 16)
    return random.Random(seed)


def _palette(spec_palette: tuple[str, ...], key: str) -> list[str]:
    r = _rng(key)
    fallback = [r.choice(SKIN_TONES), r.choice(HAIR), r.choice(OUTFITS), r.choice(ACCENTS)]
    return [*spec_palette[:4], *fallback[len(spec_palette[:4]) :]]


def _shade(hex_colour: str, factor: float) -> str:
    """Darken (<1) or lighten (>1) a hex colour."""
    h = hex_colour.lstrip("#")
    rgb = [int(h[i : i + 2], 16) for i in (0, 2, 4)]
    if factor < 1:
        rgb = [int(c * factor) for c in rgb]
    else:
        rgb = [int(c + (255 - c) * (factor - 1)) for c in rgb]
    return "#" + "".join(f"{max(0, min(255, c)):02x}" for c in rgb)


# --------------------------------------------------------------------------- portraits

BROWS = {  # (left inner dy, left outer dy, right inner dy, right outer dy)
    "neutral": (0, 0, 0, 0),
    "happy": (-4, -2, -4, -2),
    "warm": (-3, 0, -3, 0),
    "teasing": (0, 0, -10, -6),
    "sad": (-10, 4, -10, 4),
    "hurt": (-12, 4, -12, 4),
    "pained": (-14, 6, -14, 6),
    "angry": (12, -6, 12, -6),
    "suspicious": (6, 0, -8, -10),
    "nervous": (-8, 2, -8, 2),
    "shocked": (-16, -14, -16, -14),
    "determined": (8, -2, 8, -2),
}

MOUTHS = {
    "neutral": "M262 548 Q300 554 338 548",
    "happy": "M252 540 Q300 590 348 540 Q300 566 252 540 Z",
    "warm": "M262 544 Q300 568 338 544",
    "teasing": "M262 550 Q306 562 342 536",
    "sad": "M266 560 Q300 540 334 560",
    "hurt": "M268 558 Q300 546 332 558",
    "pained": "M262 556 Q280 546 300 554 Q320 546 338 556",
    "angry": "M264 560 Q300 546 336 560",
    "suspicious": "M270 552 Q300 550 330 546",
    "nervous": "M266 552 Q283 544 300 552 Q317 560 334 552",
    "determined": "M266 550 L334 550",
}


def _portrait_svg(spec: PortraitSpec) -> str:
    skin, hair, outfit, accent = _palette(spec.palette, spec.char)
    look = spec.look.lower()
    emotion = spec.emotion if spec.emotion in BROWS else "neutral"
    long_hair = any(w in look for w in ("long hair", "braid", "plait", "bun", "waves"))
    beard = any(w in look for w in ("beard", "stubble"))
    glasses = "glasses" in look or "spectacles" in look
    grey = "grey" in look or "gray" in look or "silver" in look
    if grey:
        hair = "#8b8580"
    shadow = _shade(skin, 0.82)
    lb, lo, rb, ro = BROWS[emotion]

    parts: list[str] = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 900">',
        "<defs>",
        f'<radialGradient id="g" cx="50%" cy="35%" r="65%"><stop offset="0" stop-color="{accent}" '
        'stop-opacity="0.35"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>',
        f'<linearGradient id="o" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{outfit}"/>'
        f'<stop offset="1" stop-color="{_shade(outfit, 0.55)}"/></linearGradient>',
        "</defs>",
        '<ellipse cx="300" cy="420" rx="290" ry="380" fill="url(#g)"/>',
    ]
    if long_hair:
        parts.append(
            f'<path d="M168 380 Q150 640 200 760 L400 760 Q450 640 432 380 Z" fill="{hair}"/>'
        )
    parts += [
        '<path d="M40 900 C60 720 190 660 300 660 C410 660 540 720 560 900 Z" fill="url(#o)"/>',
        f'<path d="M230 668 Q300 740 370 668" fill="none" stroke="{accent}" stroke-width="10"/>',
        f'<path d="M262 600 L262 690 Q300 712 338 690 L338 600 Z" fill="{shadow}"/>',
        f'<ellipse cx="182" cy="450" rx="18" ry="34" fill="{shadow}"/>',
        f'<ellipse cx="418" cy="450" rx="18" ry="34" fill="{shadow}"/>',
        f'<ellipse cx="300" cy="440" rx="120" ry="152" fill="{skin}"/>',
    ]
    if "earring" in look or "jhumka" in look:
        parts += [
            f'<circle cx="182" cy="496" r="9" fill="{accent}"/>',
            f'<circle cx="418" cy="496" r="9" fill="{accent}"/>',
        ]
    if beard:
        parts.append(
            f'<path d="M186 470 Q196 600 300 596 Q404 600 414 470 Q400 560 300 566 '
            f'Q200 560 186 470 Z" fill="{_shade(hair, 1.15)}" opacity="0.55"/>'
        )
    # hair front
    if long_hair:
        parts.append(
            f'<path d="M176 430 Q170 280 300 276 Q430 280 424 430 Q400 340 330 330 '
            f'Q260 360 196 380 Z" fill="{hair}"/>'
        )
    else:
        parts.append(
            f'<path d="M180 420 Q172 290 300 282 Q428 290 420 420 Q410 350 360 334 '
            f'Q300 352 230 334 Q190 350 180 420 Z" fill="{hair}"/>'
        )
    # eyes
    eye_ry = 15 if emotion == "shocked" else (8 if emotion in ("suspicious", "determined") else 12)
    for cx in (252, 348):
        parts += [
            f'<ellipse cx="{cx}" cy="452" rx="20" ry="{eye_ry}" fill="#fbf6ef"/>',
            f'<circle cx="{cx}" cy="453" r="{min(9, eye_ry)}" fill="#2a1a12"/>',
            f'<circle cx="{cx + 3}" cy="449" r="2.5" fill="#fff"/>',
        ]
    if emotion in ("sad", "hurt", "pained"):
        parts.append(
            f'<path d="M232 444 Q252 436 272 444 M328 444 Q348 436 368 444" '
            f'stroke="{shadow}" stroke-width="6" fill="none"/>'
        )
    # brows
    brow = _shade(hair, 0.9)
    parts += [
        f'<path d="M226 {418 + lo} L276 {418 + lb}" stroke="{brow}" stroke-width="8" '
        'stroke-linecap="round"/>',
        f'<path d="M324 {418 + rb} L374 {418 + ro}" stroke="{brow}" stroke-width="8" '
        'stroke-linecap="round"/>',
        f'<path d="M296 470 Q290 504 300 510 Q308 512 312 506" stroke="{shadow}" '
        'stroke-width="4" fill="none"/>',
    ]
    if glasses:
        parts.append(
            '<g fill="none" stroke="#1b1b1b" stroke-width="5"><circle cx="252" cy="452" '
            'r="30"/><circle cx="348" cy="452" r="30"/><path d="M282 452 L318 452"/></g>'
        )
    if "bindi" in look:
        parts.append('<circle cx="300" cy="404" r="6" fill="#c81d3a"/>')
    if emotion in ("happy", "warm", "teasing"):
        parts += [
            f'<ellipse cx="232" cy="500" rx="20" ry="10" fill="{accent}" opacity="0.25"/>',
            f'<ellipse cx="368" cy="500" rx="20" ry="10" fill="{accent}" opacity="0.25"/>',
        ]
    if emotion == "shocked":
        parts.append('<ellipse cx="300" cy="552" rx="16" ry="20" fill="#5b1f1f"/>')
    else:
        fill = "#7b2a2a" if emotion == "happy" else "none"
        parts.append(
            f'<path d="{MOUTHS[emotion]}" stroke="#7b2a2a" stroke-width="6" '
            f'stroke-linecap="round" fill="{fill}"/>'
        )
    if emotion == "nervous":
        parts.append('<path d="M410 380 q8 16 0 24 q-8 -8 0 -24" fill="#9fd3ff" opacity="0.8"/>')
    parts.append(f"<title>{escape(spec.char)} ({escape(emotion)})</title></svg>")
    return "".join(parts)


# --------------------------------------------------------------------------- backgrounds


def _background_svg(spec: BackgroundSpec) -> str:
    r = _rng(spec.id, spec.prompt)
    prompt = spec.prompt.lower()
    defaults = ("#2a1530", "#6b2f3f", "#2b1a17")
    given = list(spec.palette[:3])
    sky, mid, floor = [*given, *defaults[len(given) :]]
    night = any(w in prompt for w in ("night", "dusk", "evening", "dim"))
    w, h, horizon = 900, 1600, 1060

    def has(*words: str) -> bool:
        return any(word in prompt for word in words)

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        'preserveAspectRatio="xMidYMid slice">',
        "<defs>",
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky}"/>'
        f'<stop offset="1" stop-color="{mid}"/></linearGradient>',
        f'<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" '
        f'stop-color="{_shade(floor, 1.2)}"/><stop offset="1" stop-color="{_shade(floor, 0.5)}"/>'
        "</linearGradient>",
        '<radialGradient id="glow"><stop offset="0" stop-color="#ffd98a" stop-opacity="0.9"/>'
        '<stop offset="1" stop-color="#ffd98a" stop-opacity="0"/></radialGradient>',
        '<filter id="soft"><feGaussianBlur stdDeviation="6"/></filter>',
        "</defs>",
        f'<rect width="{w}" height="{h}" fill="url(#sky)"/>',
    ]
    if night and has("terrace", "city", "rooftop", "lawn", "sky", "outdoor"):
        parts += [
            f'<circle cx="{r.randint(20, 880)}" cy="{r.randint(20, 700)}" '
            f'r="{r.choice([1.5, 2, 2.5])}" fill="#fff" opacity="{r.uniform(0.3, 0.9):.2f}"/>'
            for _ in range(70)
        ]
    if has("sun", "courtyard", "haldi", "turmeric", "day"):
        parts.append(
            '<circle cx="680" cy="300" r="140" fill="#ffe08a" opacity="0.8" filter="url(#soft)"/>'
        )
    if has("city", "terrace", "rooftop"):
        x = 0
        while x < w:
            bw, bh = r.randint(50, 120), r.randint(120, 420)
            parts.append(
                f'<rect x="{x}" y="{horizon - bh}" width="{bw}" height="{bh}" '
                f'fill="{_shade(mid, 0.45)}"/>'
            )
            parts += [
                f'<rect x="{x + r.randint(6, bw - 14)}" y="{horizon - r.randint(20, bh - 10)}" '
                'width="8" height="10" fill="#ffd98a" opacity="0.7"/>'
                for _ in range(bh // 60)
            ]
            x += bw + r.randint(4, 20)
    if has("corridor", "room", "bedroom", "garage", "house", "farmhouse", "mirror"):
        wall = _shade(mid, 0.8)
        parts.append(
            f'<rect x="0" y="0" width="{w}" height="{horizon}" fill="{wall}" opacity="0.85"/>'
        )
        if has("corridor", "portrait"):
            for i, x in enumerate((90, 360, 630)):
                parts.append(
                    f'<rect x="{x}" y="380" width="180" height="230" fill="{_shade(wall, 0.6)}" '
                    f'stroke="#c9a15b" stroke-width="10"/>'
                )
                parts.append(
                    f'<circle cx="{x + 90}" cy="300" r="60" fill="url(#glow)" '
                    f'opacity="{0.6 + 0.1 * i:.1f}"/>'
                )
        if has("mirror", "bride"):
            parts.append(
                '<ellipse cx="450" cy="560" rx="170" ry="240" fill="#9fb6c9" '
                'stroke="#c9a15b" stroke-width="16" opacity="0.6"/>'
            )
        if has("window", "bedroom", "letters", "room"):
            parts.append(
                f'<rect x="560" y="260" width="240" height="320" fill="{sky}" '
                'stroke="#3b2a20" stroke-width="16"/>'
            )
        if has("garage", "car"):
            parts.append(
                f'<path d="M140 1180 Q180 1040 330 1020 L560 1020 Q720 1030 770 1180 Z" '
                f'fill="{_shade(floor, 0.35)}"/>'
            )
            parts += [f'<circle cx="{cx}" cy="1190" r="56" fill="#111"/>' for cx in (250, 650)]
            parts.append('<rect x="60" y="640" width="320" height="24" fill="#3b2a20"/>')
        parts.append('<circle cx="160" cy="700" r="120" fill="url(#glow)" opacity="0.5"/>')
    if has("stage", "spotlight"):
        parts.append(
            f'<rect x="80" y="320" width="740" height="700" fill="{_shade(mid, 1.25)}" '
            'opacity="0.35" rx="30"/>'
        )
        parts += [
            f'<path d="M{x} 0 L{x - 220} {horizon} L{x + 220} {horizon} Z" fill="#fff4d6" '
            'opacity="0.12"/>'
            for x in (300, 600)
        ]
    if has("mandap", "arch"):
        parts.append(
            f'<path d="M150 {horizon} L150 520 Q450 260 750 520 L750 {horizon}" '
            'fill="none" stroke="#f4a340" stroke-width="34"/>'
        )
    if has("fire", "sacred", "diya"):
        parts.append(
            f'<ellipse cx="450" cy="{horizon + 60}" rx="70" ry="110" fill="#ff9a3c" '
            'filter="url(#soft)" opacity="0.85"/>'
        )
    if has("marigold", "fairy", "string", "lights", "flower"):
        for row in range(3):
            y0 = 140 + row * 170
            sag = r.randint(60, 110)
            parts.append(
                f'<path d="M-20 {y0} Q450 {y0 + sag * 2} 920 {y0}" stroke="#2a1a12" '
                'stroke-width="3" fill="none" opacity="0.6"/>'
            )
            for i in range(1, 18):
                t = i / 18
                px = -20 + 940 * t
                py = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * (y0 + sag * 2) + t**2 * y0
                colour = "#f4a340" if has("marigold") and i % 2 else "#ffe9a8"
                parts.append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="9" fill="{colour}"/>')
                parts.append(
                    f'<circle cx="{px:.0f}" cy="{py:.0f}" r="26" fill="url(#glow)" opacity="0.5"/>'
                )
    parts.append(
        f'<rect x="0" y="{horizon}" width="{w}" height="{h - horizon}" fill="url(#floor)"/>'
    )
    parts += [
        f'<circle cx="{r.randint(0, w)}" cy="{r.randint(200, 1300)}" r="{r.randint(20, 60)}" '
        f'fill="url(#glow)" opacity="{r.uniform(0.1, 0.35):.2f}"/>'
        for _ in range(10)
    ]
    parts.append(f"<title>{escape(spec.id)}</title></svg>")
    return "".join(parts)


@IMAGE_GENERATORS.register("placeholder")
class PlaceholderArt(ImageGenerator):
    extension = "svg"

    def background(self, spec: BackgroundSpec) -> bytes | None:
        return _background_svg(spec).encode("utf-8")

    def portrait(self, spec: PortraitSpec) -> bytes | None:
        return _portrait_svg(spec).encode("utf-8")
