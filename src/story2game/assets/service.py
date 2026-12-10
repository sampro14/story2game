"""Turn art direction into an asset manifest and generate every file once.

Assets are the real cost driver, so every generated file is cached by a hash
of (generator, kind, spec): regenerating a build only pays for what changed.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from story2game.assets import placeholder_art as _art  # noqa: F401 - registers generators
from story2game.assets import placeholder_audio as _audio  # noqa: F401
from story2game.assets.base import (
    AUDIO_GENERATORS,
    IMAGE_GENERATORS,
    VOICE_GENERATORS,
    AudioGenerator,
    AudioSpec,
    BackgroundSpec,
    ImageGenerator,
    PortraitSpec,
    VoiceGenerator,
    VoiceSpec,
)
from story2game.config import AssetSettings
from story2game.log import get_logger
from story2game.schemas.agents import ArtDirection
from story2game.schemas.bible import StoryBible
from story2game.schemas.common import SYSTEM_SPEAKERS, Emotion
from story2game.schemas.game import Game, iter_beats, iter_lines
from story2game.schemas.manifest import (
    AssetManifest,
    AudioAsset,
    BackgroundAsset,
    PortraitAsset,
    VoiceAsset,
)
from story2game.storage import Storage

log = get_logger(__name__)


@dataclass(frozen=True)
class Generators:
    image: ImageGenerator
    audio: AudioGenerator
    voice: VoiceGenerator
    names: tuple[str, str, str]


class AssetGeneratorFactory:
    @staticmethod
    def create(settings: AssetSettings) -> Generators:
        return Generators(
            image=IMAGE_GENERATORS.get(settings.image)(),
            audio=AUDIO_GENERATORS.get(settings.audio)(),
            voice=VOICE_GENERATORS.get(settings.voice)(),
            names=(settings.image, settings.audio, settings.voice),
        )


class AssetCache:
    """Content cache on local disk, keyed by a hash of what produced the asset."""

    def __init__(self, directory: Path | None) -> None:
        self.dir = directory
        self.hits = 0
        self.misses = 0

    def get_or_make(self, key: str, make: Callable[[], bytes | None]) -> bytes | None:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        path = self.dir / digest[:2] / digest if self.dir else None
        if path is not None and path.is_file():
            self.hits += 1
            return path.read_bytes()
        self.misses += 1
        data = make()
        if data is not None and path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return data


class AssetService:
    def __init__(self, generators: Generators, storage: Storage, cache: AssetCache) -> None:
        self.gen = generators
        self.storage = storage
        self.cache = cache

    @classmethod
    def from_settings(cls, settings: AssetSettings, storage: Storage) -> AssetService:
        return cls(AssetGeneratorFactory.create(settings), storage, AssetCache(settings.cache_dir))

    def build(self, game: Game, bible: StoryBible, art: ArtDirection, prefix: str) -> AssetManifest:
        """Generate every asset the game needs under ``<prefix>/assets/``."""
        manifest = AssetManifest(style=art.style)
        image, audio, voice = (name != "none" for name in self.gen.names)
        if image:
            self._backgrounds(game, bible, art, prefix, manifest)
            self._portraits(game, bible, art, prefix, manifest)
        if audio:
            self._audio(game, art, prefix, manifest)
        if voice:
            self._voice(game, bible, prefix, manifest)
        log.info(
            "assets_built",
            backgrounds=len(manifest.backgrounds),
            portraits=len(manifest.portraits),
            audio=len(manifest.audio),
            voice=len(manifest.voice),
            cache_hits=self.cache.hits,
            cache_misses=self.cache.misses,
        )
        return manifest

    def _save(self, prefix: str, rel: str, data: bytes) -> str:
        self.storage.write_bytes(f"{prefix}/{rel}", data)
        return rel

    def _backgrounds(
        self, game: Game, bible: StoryBible, art: ArtDirection, prefix: str, manifest: AssetManifest
    ) -> None:
        prompts = {b.id: b for b in art.backgrounds}
        locations = {loc.id: loc for loc in bible.locations}
        ext = self.gen.image.extension
        for bg in dict.fromkeys(s.bg for s in game.scenes):
            given = prompts.get(bg)
            loc = locations.get(bg)
            prompt = given.prompt if given else (loc.description if loc else bg)
            spec = BackgroundSpec(
                id=bg, prompt=prompt, palette=tuple(given.palette) if given else ()
            )
            data = self.cache.get_or_make(
                f"{self.gen.names[0]}|bg|{spec}", partial(self.gen.image.background, spec)
            )
            if data is None:
                continue
            rel = self._save(prefix, f"assets/bg/{bg}.{ext}", data)
            manifest.backgrounds.append(BackgroundAsset(id=bg, prompt=prompt, file=rel))

    def _portraits(
        self, game: Game, bible: StoryBible, art: ArtDirection, prefix: str, manifest: AssetManifest
    ) -> None:
        looks = {c.id: c for c in art.characters}
        emotions: dict[str, set[str]] = {}
        for scene in game.scenes:
            for char in scene.cast:
                emotions.setdefault(char, set())
            for _, beat in iter_beats(scene):
                if beat.s in game.character_ids():
                    emotions.setdefault(beat.s, set())
                    if beat.emotion:
                        emotions[beat.s].add(str(beat.emotion))
        ext = self.gen.image.extension
        for char, used in emotions.items():
            look_spec = looks.get(char)
            character = bible.character(char)
            look = look_spec.look if look_spec else (character.role if character else char)
            palette = tuple(look_spec.palette) if look_spec else ()
            ref_spec = PortraitSpec(char=char, emotion="neutral", look=look, palette=palette)
            ref = self.cache.get_or_make(
                f"{self.gen.names[0]}|ref|{ref_spec}", partial(self.gen.image.portrait, ref_spec)
            )
            if ref is None:
                continue
            ref_rel = self._save(prefix, f"assets/char/{char}_ref.{ext}", ref)
            for emotion in [e.value for e in Emotion if e.value in used | {"neutral"}]:
                spec = PortraitSpec(
                    char=char, emotion=emotion, look=look, palette=palette, reference=ref
                )
                data = self.cache.get_or_make(
                    f"{self.gen.names[0]}|portrait|{spec}",
                    partial(self.gen.image.portrait, spec),
                )
                if data is None:
                    continue
                rel = self._save(prefix, f"assets/char/{char}_{emotion}.{ext}", data)
                manifest.portraits.append(
                    PortraitAsset(char=char, emotion=emotion, ref=ref_rel, file=rel)
                )

    def _audio(self, game: Game, art: ArtDirection, prefix: str, manifest: AssetManifest) -> None:
        prompts = {a.id: a.prompt for a in art.audio}
        wanted: dict[str, tuple[str, str]] = {}
        for scene in game.scenes:
            if scene.ambience:
                wanted[scene.ambience] = ("ambience", prompts.get(scene.ambience, scene.ambience))
            for _, beat in iter_beats(scene):
                if beat.music:
                    wanted[f"music_{beat.music}"] = ("music", f"{beat.music} underscore")
                if beat.sfx:
                    wanted[f"sfx_{beat.sfx}"] = ("sfx", str(beat.sfx).replace("_", " "))
        for ending in game.endings:
            if ending.music:
                wanted[f"music_{ending.music}"] = ("music", f"{ending.music} underscore")
        ext = self.gen.audio.extension
        for audio_id, (kind, prompt) in wanted.items():
            spec = AudioSpec(id=audio_id, kind=kind, prompt=prompt)
            data = self.cache.get_or_make(
                f"{self.gen.names[1]}|audio|{spec}", partial(self.gen.audio.generate, spec)
            )
            if data is None:
                continue
            rel = self._save(prefix, f"assets/audio/{audio_id}.{ext}", data)
            manifest.audio.append(
                AudioAsset(
                    id=audio_id,
                    kind=kind,
                    prompt=prompt,
                    file=rel,
                )
            )

    def _voice(self, game: Game, bible: StoryBible, prefix: str, manifest: AssetManifest) -> None:
        ext = self.gen.voice.extension
        for line in iter_lines(game.scenes, game.player.id):
            if line.speaker in SYSTEM_SPEAKERS or line.speaker == game.player.id:
                continue
            character = bible.character(line.speaker)
            spec = VoiceSpec(
                line_id=line.line_id,
                char=line.speaker,
                text=line.text,
                voice=character.voice if character else "",
            )
            data = self.cache.get_or_make(
                f"{self.gen.names[2]}|voice|{spec}", partial(self.gen.voice.synthesize, spec)
            )
            if data is None:
                continue
            rel = self._save(prefix, f"assets/vo/{line.line_id.replace('.', '_')}.{ext}", data)
            manifest.voice.append(
                VoiceAsset(line_id=line.line_id, char=line.speaker, text=line.text, file=rel)
            )
