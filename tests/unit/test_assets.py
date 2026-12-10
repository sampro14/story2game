from __future__ import annotations

import wave
from io import BytesIO
from pathlib import Path

from story2game.assets import AssetCache, AssetService, Generators
from story2game.assets.base import NoVoice
from story2game.assets.placeholder_art import PlaceholderArt
from story2game.assets.placeholder_audio import PlaceholderAudio
from story2game.schemas import ArtDirection, Game, StoryBible
from story2game.storage import MemoryStorage


def service(tmp_path: Path) -> tuple[AssetService, MemoryStorage]:
    storage = MemoryStorage()
    gens = Generators(
        PlaceholderArt(), PlaceholderAudio(), NoVoice(), ("placeholder", "placeholder", "none")
    )
    return AssetService(gens, storage, AssetCache(tmp_path / "cache")), storage


def test_manifest_covers_everything_the_game_uses(
    tmp_path: Path, game: Game, bible: StoryBible
) -> None:
    svc, storage = service(tmp_path)
    art = ArtDirection(style="s", characters=[], backgrounds=[])
    manifest = svc.build(game, bible, art, "builds/x")
    assert {b.id for b in manifest.backgrounds} == {s.bg for s in game.scenes}
    portraits = {(p.char, p.emotion) for p in manifest.portraits}
    for scene in game.scenes:
        for beat in scene.beats:
            if beat.emotion and beat.s in game.character_ids():
                assert (beat.s, beat.emotion.value) in portraits
    audio_ids = {a.id for a in manifest.audio}
    assert {"amb_party", "music_festive", "sfx_phone_buzz", "music_finale"} <= audio_ids
    assert manifest.voice == []
    for asset in [*manifest.backgrounds, *manifest.portraits, *manifest.audio]:
        assert storage.exists(f"builds/x/{asset.file}")


def test_assets_are_cached_and_deterministic(tmp_path: Path, game: Game, bible: StoryBible) -> None:
    svc, storage = service(tmp_path)
    art = ArtDirection(style="s", characters=[], backgrounds=[])
    svc.build(game, bible, art, "builds/a")
    first = storage.read_bytes("builds/a/assets/bg/terrace.svg")
    misses = svc.cache.misses
    svc.build(game, bible, art, "builds/b")
    assert svc.cache.misses == misses
    assert storage.read_bytes("builds/b/assets/bg/terrace.svg") == first


def test_placeholder_audio_is_valid_wav() -> None:
    from story2game.assets.base import AudioSpec

    data = PlaceholderAudio().generate(AudioSpec("sfx_heartbeat", "sfx", ""))
    assert data is not None
    with wave.open(BytesIO(data)) as wav:
        assert wav.getnchannels() == 1 and wav.getnframes() > 0
