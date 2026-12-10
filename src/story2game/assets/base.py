"""Asset generator interfaces. Real image/voice/music providers implement these."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from story2game.registry import Registry


@dataclass(frozen=True)
class BackgroundSpec:
    id: str
    prompt: str
    palette: tuple[str, ...] = ()


@dataclass(frozen=True)
class PortraitSpec:
    char: str
    emotion: str
    look: str
    palette: tuple[str, ...] = ()
    reference: bytes | None = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class AudioSpec:
    id: str
    kind: str  # ambience | music | sfx
    prompt: str


@dataclass(frozen=True)
class VoiceSpec:
    line_id: str
    char: str
    text: str
    voice: str


class ImageGenerator(ABC):
    """Paints backgrounds and portraits. Returning ``None`` means "no asset"."""

    extension = "png"

    @abstractmethod
    def background(self, spec: BackgroundSpec) -> bytes | None: ...

    @abstractmethod
    def portrait(self, spec: PortraitSpec) -> bytes | None:
        """``spec.reference`` holds the character's reference image, for consistency."""


class AudioGenerator(ABC):
    extension = "mp3"

    @abstractmethod
    def generate(self, spec: AudioSpec) -> bytes | None: ...


class VoiceGenerator(ABC):
    extension = "mp3"

    @abstractmethod
    def synthesize(self, spec: VoiceSpec) -> bytes | None: ...


IMAGE_GENERATORS: Registry[ImageGenerator] = Registry("image generator")
AUDIO_GENERATORS: Registry[AudioGenerator] = Registry("audio generator")
VOICE_GENERATORS: Registry[VoiceGenerator] = Registry("voice generator")


@IMAGE_GENERATORS.register("none")
class NoImages(ImageGenerator):
    def background(self, spec: BackgroundSpec) -> bytes | None:
        return None

    def portrait(self, spec: PortraitSpec) -> bytes | None:
        return None


@AUDIO_GENERATORS.register("none")
class NoAudio(AudioGenerator):
    def generate(self, spec: AudioSpec) -> bytes | None:
        return None


@VOICE_GENERATORS.register("none")
class NoVoice(VoiceGenerator):
    def synthesize(self, spec: VoiceSpec) -> bytes | None:
        return None
