"""XP levels and daily streaks."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable

TITLES = ("Beginner", "Learner", "Problem Solver", "Coder", "Analyst", "Engineer", "Expert", "Master")


@dataclass(frozen=True)
class Level:
    level: int
    title: str
    xp: int
    floor: int
    ceiling: int
    progress: float


def level_info(xp: int) -> Level:
    xp = max(0, int(xp))
    level = int(math.sqrt(xp / 150)) + 1
    floor, ceiling = 150 * (level - 1) ** 2, 150 * level ** 2
    return Level(level, TITLES[min(level - 1, len(TITLES) - 1)], xp, floor, ceiling, (xp - floor) / (ceiling - floor))


def local_days(stamps: Iterable[str]) -> list[date]:
    tz = datetime.now().astimezone().tzinfo
    days = set()
    for s in stamps:
        try:
            days.add(datetime.fromisoformat(s).astimezone(tz).date())
        except ValueError:
            continue
    return sorted(days)


def streaks(days: Iterable[date], today: date | None = None) -> tuple[int, int]:
    """(current, best) consecutive-day streaks; today may still be pending."""
    today = today or date.today()
    ordered = sorted(set(days))
    if not ordered:
        return 0, 0
    best = run = 1
    for prev, cur in zip(ordered, ordered[1:]):
        run = run + 1 if cur - prev == timedelta(days=1) else 1
        best = max(best, run)
    current = 0
    if ordered[-1] >= today - timedelta(days=1):
        current, cursor = 1, ordered[-1]
        for d in reversed(ordered[:-1]):
            if cursor - d == timedelta(days=1):
                current, cursor = current + 1, d
            else:
                break
    return current, best
