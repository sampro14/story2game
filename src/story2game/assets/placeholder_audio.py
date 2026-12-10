"""Procedural placeholder audio: small WAV loops and one-shots, no model needed.

Moods map to chords (major for warm scenes, minor for tension); SFX are
synthesised from envelopes, tones and noise. 8-bit mono at 11 kHz keeps the
files small enough to commit with the example.
"""

from __future__ import annotations

import io
import math
import random
import wave
from collections.abc import Callable

from story2game.assets.base import AUDIO_GENERATORS, AudioGenerator, AudioSpec

RATE = 11025
Signal = Callable[[float], float]

CHORDS = {  # semitone offsets from A3 (220 Hz)
    "calm": [0, 4, 7, 12],
    "festive": [3, 7, 10, 15],
    "tender": [-2, 2, 5, 9],
    "tension_low": [0, 3, 6, 10],
    "tension_high": [1, 4, 7, 13],
    "finale": [5, 9, 12, 17],
}


def _hz(semitones: float) -> float:
    return 220.0 * 2 ** (semitones / 12)


def _render(seconds: float, fn: Signal, gain: float = 0.6) -> bytes:
    n = int(seconds * RATE)
    frames = bytearray(n)
    for i in range(n):
        v = max(-1.0, min(1.0, fn(i / RATE) * gain))
        frames[i] = int(128 + v * 127)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(1)
        wav.setframerate(RATE)
        wav.writeframes(bytes(frames))
    return buf.getvalue()


def _noise(seed: str) -> Signal:
    rng = random.Random(seed)
    table = [rng.uniform(-1, 1) for _ in range(RATE)]
    return lambda t: table[int(t * RATE) % RATE]


def _env(t: float, attack: float, decay: float) -> float:
    return (
        min(1.0, t / attack) * math.exp(-max(0.0, t - attack) / decay)
        if attack
        else math.exp(-t / decay)
    )


def _pad(chord: list[int], seconds: float) -> Signal:
    freqs = [_hz(s) for s in chord]

    def fn(t: float) -> float:
        # seamless loop: fade the slow swell to the same value at both ends
        swell = 0.75 + 0.25 * math.sin(2 * math.pi * t / seconds)
        return swell * sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)

    return fn


def _music(mood: str) -> bytes:
    if mood == "sting_reveal":
        noise = _noise("sting")
        return _render(
            1.6,
            lambda t: (
                sum(math.sin(2 * math.pi * _hz(s) * t) for s in (-12, -11, -6))
                / 3
                * _env(t, 0.01, 0.6)
                + 0.3 * noise(t) * _env(t, 0.005, 0.08)
            ),
        )
    seconds = 4.0
    return _render(seconds, _pad(CHORDS.get(mood, CHORDS["calm"]), seconds), gain=0.45)


def _ambience(seed: str) -> bytes:
    noise = _noise(seed)
    rng = random.Random(seed)
    hum = rng.choice([55.0, 65.0, 73.4])

    def fn(t: float) -> float:
        rumble = 0.25 * math.sin(2 * math.pi * hum * t)
        smoothed = sum(noise(t - k / RATE) for k in range(6)) / 6  # cheap low-pass
        return rumble + 0.5 * smoothed * (0.8 + 0.2 * math.sin(2 * math.pi * t / 4))

    return _render(4.0, fn, gain=0.4)


def _sfx(tag: str) -> bytes:
    noise = _noise(tag)
    makers: dict[str, tuple[float, Signal]] = {
        "phone_buzz": (
            1.0,
            lambda t: (
                (1 if math.sin(2 * math.pi * 170 * t) > 0 else -1)
                * (1 if (t % 0.5) < 0.3 else 0)
                * 0.5
            ),
        ),
        "paper": (0.5, lambda t: noise(t) * _env(t, 0.02, 0.12)),
        "footsteps": (1.2, lambda t: math.sin(2 * math.pi * 90 * t) * _env(t % 0.4, 0.005, 0.05)),
        "door": (
            0.8,
            lambda t: (math.sin(2 * math.pi * 70 * t) + 0.4 * noise(t)) * _env(t, 0.005, 0.15),
        ),
        "crowd_cheer": (2.0, lambda t: noise(t) * min(1.0, t * 2) * _env(t, 0.6, 0.8)),
        "camera_shutter": (
            0.35,
            lambda t: noise(t) * (_env(t, 0.002, 0.02) + _env(max(0.0, t - 0.12), 0.002, 0.02)),
        ),
        "heartbeat": (
            1.2,
            lambda t: (
                math.sin(2 * math.pi * 55 * t)
                * (_env(t % 0.9, 0.01, 0.06) + 0.7 * _env(max(0.0, t % 0.9 - 0.22), 0.01, 0.06))
            ),
        ),
        "glass_clink": (
            1.0,
            lambda t: (
                (math.sin(2 * math.pi * 2093 * t) + math.sin(2 * math.pi * 3136 * t))
                / 2
                * _env(t, 0.002, 0.25)
            ),
        ),
    }
    seconds, fn = makers.get(tag, (0.4, lambda t: noise(t) * _env(t, 0.01, 0.1)))
    return _render(seconds, fn)


@AUDIO_GENERATORS.register("placeholder")
class PlaceholderAudio(AudioGenerator):
    extension = "wav"

    def generate(self, spec: AudioSpec) -> bytes | None:
        if spec.kind == "music":
            return _music(spec.id.removeprefix("music_"))
        if spec.kind == "sfx":
            return _sfx(spec.id.removeprefix("sfx_"))
        return _ambience(spec.id)
