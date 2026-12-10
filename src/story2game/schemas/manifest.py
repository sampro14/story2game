"""Asset manifest: every file the runtime may load, with the prompt that made it."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from story2game.schemas.common import Model


class BackgroundAsset(Model):
    id: str
    prompt: str
    file: str


class PortraitAsset(Model):
    char: str
    emotion: str
    ref: str = Field(description="reference image every expression is generated from")
    file: str


class VoiceAsset(Model):
    line_id: str
    char: str
    text: str
    file: str


class AudioAsset(Model):
    id: str
    kind: Literal["ambience", "music", "sfx"]
    prompt: str
    file: str


class AssetManifest(Model):
    style: str = ""
    backgrounds: list[BackgroundAsset] = Field(default_factory=list)
    portraits: list[PortraitAsset] = Field(default_factory=list)
    voice: list[VoiceAsset] = Field(default_factory=list)
    audio: list[AudioAsset] = Field(default_factory=list)
