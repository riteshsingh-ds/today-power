"""Question engine: serves never-repeating questions from generators plus the curated bank."""
from __future__ import annotations

import random
from datetime import date
from typing import Iterable, Optional

from . import config, subjects
from .bank.data import BANK
from .generators import REGISTRY
from .qtypes import GenerationError, Question, Raw, build_question

LEVEL_WEIGHTS = {"Easy": 35, "Medium": 40, "Hard": 25}


class Exhausted(Exception):
    """No unseen question could be produced (practically impossible with generators)."""


def _bank_questions(subject: str) -> list[Question]:
    out = []
    for diff, topic, text, correct, wrong, why in BANK.get(subject, []):
        raw = Raw(text, correct, list(wrong), why, topic)
        out.append(build_question(subject, topic, diff, raw, random.Random(text), "bank"))
    return out


_BANK_CACHE: dict[str, list[Question]] = {}


def bank(subject: str) -> list[Question]:
    if subject not in _BANK_CACHE:
        _BANK_CACHE[subject] = _bank_questions(subject)
    return _BANK_CACHE[subject]


def capacity(subject: str) -> dict:
    gens = REGISTRY.get(subject, [])
    return {"bank": len(bank(subject)), "generators": len(gens), "topics": len({g.topic for g in gens})}


def _generate(subject: str, rng: random.Random, difficulty: str, topics: Optional[Iterable[str]],
              exclude: set[str], topic_use: dict[str, int], attempts: int = 250) -> Optional[Question]:
    allowed = set(topics) if topics else None
    gens = [g for g in REGISTRY.get(subject, []) if difficulty in g.levels and (allowed is None or g.topic in allowed)]
    if not gens:
        return None
    for _ in range(attempts):
        weights = [1.0 / (1 + topic_use.get(g.topic, 0)) for g in gens]       # spread across topics
        gen = rng.choices(gens, weights=weights, k=1)[0]
        try:
            q = build_question(subject, gen.topic, difficulty, gen.fn(rng, difficulty), rng, "gen")
        except (GenerationError, ZeroDivisionError, ValueError, IndexError, KeyError, AssertionError):
            continue
        if q.qid not in exclude:
            return q
    return None


def next_question(subject: str, rng: random.Random, *, difficulty: Optional[str] = None,
                  topics: Optional[Iterable[str]] = None, seen: Optional[set[str]] = None,
                  used: Optional[set[str]] = None, topic_use: Optional[dict[str, int]] = None,
                  bank_share: float = 0.3) -> Question:
    """One question the user has never seen (``seen``) and that is not already in this session (``used``)."""
    seen, used, topic_use = seen or set(), used or set(), topic_use if topic_use is not None else {}
    exclude = seen | used
    level = difficulty or rng.choices(list(LEVEL_WEIGHTS), weights=list(LEVEL_WEIGHTS.values()), k=1)[0]
    allowed = set(topics) if topics else None
    pool = [q for q in bank(subject) if q.qid not in exclude and q.difficulty == level and (allowed is None or q.topic in allowed)]
    if pool and rng.random() < bank_share:
        q = rng.choice(pool)
    else:
        q = _generate(subject, rng, level, topics, exclude, topic_use)
        if q is None and pool:
            q = rng.choice(pool)
        if q is None:                                       # any difficulty as a last resort
            for other in config.DIFFICULTIES:
                q = _generate(subject, rng, other, topics, exclude, topic_use, attempts=60)
                if q:
                    break
        if q is None:
            raise Exhausted(f"No unseen questions left for {subject}")
    topic_use[q.topic] = topic_use.get(q.topic, 0) + 1
    return q


def build_exam(subject: str, rng: random.Random, seen: set[str]) -> list[Question]:
    """A certification exam following the blueprint (Easy/Medium/Hard counts), all unseen and unique."""
    used: set[str] = set()
    topic_use: dict[str, int] = {}
    questions: list[Question] = []
    for level, count in config.EXAM_BLUEPRINT.items():
        for _ in range(count):
            q = next_question(subject, rng, difficulty=level, seen=seen, used=used, topic_use=topic_use, bank_share=0.25)
            used.add(q.qid)
            questions.append(q)
    rng.shuffle(questions)
    return questions


def build_daily(day: date, seen: set[str]) -> list[Question]:
    """Same 10 mixed-subject questions for everyone on ``day``; any question this user already saw is swapped."""
    subs = [s.id for s in subjects.SUBJECTS]
    order_rng = random.Random(f"dbc-daily-{day.isoformat()}")
    plan = [(order_rng.choice(subs), ("Easy", "Medium", "Medium", "Hard")[i % 4]) for i in range(config.DAILY_QUESTIONS)]
    used: set[str] = set()
    out: list[Question] = []
    topic_use: dict[str, int] = {}
    for i, (sid, level) in enumerate(plan):
        rng = random.Random(f"dbc-daily-{day.isoformat()}-{i}")
        q = next_question(sid, rng, difficulty=level, seen=set(), used=used, topic_use={}, bank_share=0.0)
        if q.qid in seen:                                    # user-specific replacement keeps the no-repeat promise
            q = next_question(sid, random.Random(f"{day}-{i}-swap-{len(seen)}"), difficulty=level, seen=seen, used=used, topic_use=topic_use, bank_share=0.0)
        used.add(q.qid)
        out.append(q)
    return out
