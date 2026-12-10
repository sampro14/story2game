"""Shared base model, condition language and fixed direction vocabularies."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator


class Model(BaseModel):
    """Strict base: unknown keys are rejected so agent mistakes surface early."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    def to_json_dict(self) -> dict[str, Any]:
        """Serialise the way the runtime expects (aliases on, nulls dropped)."""
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)


class Condition(Model):
    """The tiny condition language. Exactly one key must be set.

    ``{"f": "flag"}``             flag is set
    ``{"rel": ["kavya", 50]}``    kavya trust >= 50
    ``{"any": [cond, ...]}``      OR
    ``{"all": [cond, ...]}``      AND
    """

    f: str | None = None
    rel: tuple[str, int] | None = None
    any: list[Condition] | None = None
    all: list[Condition] | None = None

    @model_validator(mode="after")
    def _exactly_one(self) -> Condition:
        set_keys = [k for k in ("f", "rel", "any", "all") if getattr(self, k) is not None]
        if len(set_keys) != 1:
            raise ValueError(f"condition needs exactly one of f/rel/any/all, got {set_keys}")
        return self

    def flags(self) -> set[str]:
        """Every flag this condition reads."""
        if self.f is not None:
            return {self.f}
        children = self.any or self.all or []
        out: set[str] = set()
        for child in children:
            out |= child.flags()
        return out

    def characters(self) -> set[str]:
        """Every character whose trust this condition reads."""
        if self.rel is not None:
            return {self.rel[0]}
        children = self.any or self.all or []
        out: set[str] = set()
        for child in children:
            out |= child.characters()
        return out


class Emotion(StrEnum):
    NEUTRAL = "neutral"
    HAPPY = "happy"
    WARM = "warm"
    TEASING = "teasing"
    SAD = "sad"
    HURT = "hurt"
    PAINED = "pained"
    ANGRY = "angry"
    SUSPICIOUS = "suspicious"
    NERVOUS = "nervous"
    SHOCKED = "shocked"
    DETERMINED = "determined"


class Cam(StrEnum):
    WIDE = "wide"
    TWO_SHOT = "two_shot"
    CLOSEUP = "closeup"
    DOLLY_IN = "dolly_in"


class Music(StrEnum):
    CALM = "calm"
    FESTIVE = "festive"
    TENSION_LOW = "tension_low"
    TENSION_HIGH = "tension_high"
    STING_REVEAL = "sting_reveal"
    TENDER = "tender"
    FINALE = "finale"


class Sfx(StrEnum):
    PHONE_BUZZ = "phone_buzz"
    PAPER = "paper"
    FOOTSTEPS = "footsteps"
    DOOR = "door"
    CROWD_CHEER = "crowd_cheer"
    CAMERA_SHUTTER = "camera_shutter"
    HEARTBEAT = "heartbeat"
    GLASS_CLINK = "glass_clink"


class Intent(StrEnum):
    OPEN = "open"
    GUARDED = "guarded"
    BOLD = "bold"


NARRATOR = "narr"
PHONE = "phone"
SYSTEM_SPEAKERS = frozenset({NARRATOR, PHONE})
