"""Generator registry: ``@register(subject, topic, levels)`` adds a question template."""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable

from ..qtypes import Raw

LEVELS = ("Easy", "Medium", "Hard")


@dataclass(frozen=True)
class Gen:
    subject: str
    topic: str
    key: str
    levels: tuple[str, ...]
    fn: Callable[[random.Random, str], Raw]


REGISTRY: dict[str, list[Gen]] = {}


def register(subject: str, topic: str, levels: tuple[str, ...] = LEVELS):
    def deco(fn):
        REGISTRY.setdefault(subject, []).append(Gen(subject, topic, fn.__name__, tuple(levels), fn))
        return fn
    return deco
