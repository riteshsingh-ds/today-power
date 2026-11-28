"""Question data types and helpers shared by every generator and the curated banks."""
from __future__ import annotations

import ast
import hashlib
import random
import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Sequence


class GenerationError(Exception):
    """A generator could not build a valid question for these random parameters (the engine retries)."""


@dataclass(frozen=True)
class Question:
    qid: str                  # stable id; the same question always has the same id (used for no-repeat)
    subject: str
    topic: str
    difficulty: str
    text: str                 # markdown; may include a fenced code block or a table
    options: tuple[str, ...]  # exactly four, already shuffled
    answer_index: int
    explanation: str
    kind: str                 # "gen" (generated) or "bank" (curated)

    @property
    def answer(self) -> str:
        return self.options[self.answer_index]


@dataclass
class Raw:
    """What a generator returns before options are shuffled."""
    text: str
    correct: str
    wrong: list[str]
    explanation: str
    topic: str = ""
    extra: dict = field(default_factory=dict)


def make_qid(subject: str, text: str, correct: str) -> str:
    return hashlib.sha1(f"{subject}|{text}|{correct}".encode()).hexdigest()[:16]


def mutate_output(correct: str, rng: random.Random) -> list[str]:
    """Last-resort plausible wrong answers derived from the correct one (numbers nudged, lists reordered...)."""
    out: list[str] = []
    for m in list(re.finditer(r"-?\d+(?:\.\d+)?", correct))[:8]:
        text = m.group()
        for delta in (1, -1, 2):
            try:
                v = float(text) + delta if "." in text else int(text) + delta
            except ValueError:
                continue
            new = f"{v:.{len(text.split('.')[1])}f}" if "." in text else str(v)
            out.append(correct[: m.start()] + new + correct[m.end():])
    try:
        val = ast.literal_eval(correct)
        if isinstance(val, (list, tuple)) and len(val) > 1:
            for alt in (list(reversed(val)), list(val)[:-1], list(val)[1:], sorted(val, key=str)):
                text = str(type(val)(alt)) if isinstance(val, tuple) else str(alt)
                out.append(text)
    except (ValueError, SyntaxError):
        pass
    if correct.isalpha():
        out += [correct[::-1], correct.swapcase(), correct[1:] + correct[:1]]
    rng.shuffle(out)
    return [o for o in out if o != correct]


def build_question(subject: str, topic: str, difficulty: str, raw: Raw, rng: random.Random, kind: str) -> Question:
    """Validate a Raw question (4 distinct options) and shuffle it."""
    correct = str(raw.correct).strip()
    if not correct:
        raise GenerationError("empty correct answer")        # blank options are unreadable; the engine retries
    wrong: list[str] = []
    for w in raw.wrong:
        w = str(w).strip()
        if w and w != correct and w not in wrong:
            wrong.append(w)
    non_negative = re.fullmatch(r"\d+(\.\d+)?", correct) is not None      # counts / sizes / percentages never go below zero
    drop_neg = lambda items: [w for w in items if not (non_negative and re.fullmatch(r"-\d+(\.\d+)?", w))]  # noqa: E731
    wrong = drop_neg(wrong)
    if len(wrong) < 3:
        for w in drop_neg(mutate_output(correct, rng)):
            if w not in wrong:
                wrong.append(w)
            if len(wrong) >= 3:
                break
    if len(wrong) < 3:
        raise GenerationError("fewer than 3 distinct distractors")
    options = [correct] + rng.sample(wrong, 3) if len(wrong) > 3 else [correct] + wrong
    rng.shuffle(options)
    return Question(
        qid=make_qid(subject, raw.text, correct), subject=subject, topic=raw.topic or topic,
        difficulty=difficulty, text=raw.text.strip(), options=tuple(options),
        answer_index=options.index(correct), explanation=raw.explanation.strip(), kind=kind,
    )


# ----------------------------------------------------------------- number formatting
def fmt(x) -> str:
    """Format numbers without trailing noise: 3.0 -> 3, 2.50 -> 2.5, Fraction(1, 2) -> 1/2."""
    if isinstance(x, Fraction):
        return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"
    if isinstance(x, float):
        if x == int(x):
            return str(int(x))
        return f"{x:.4f}".rstrip("0").rstrip(".")
    return str(x)


def round_to(x: float, places: int = 2) -> str:
    s = f"{x:.{places}f}"
    return s


def num_distractors(correct, rng: random.Random, *, integer: bool = True, positive: bool = False,
                    places: int = 2, count: int = 6) -> list[str]:
    """Plausible wrong numbers around ``correct`` (strings, all different from the answer)."""
    c = float(correct)
    cand: set[float] = set()
    if integer:
        ci = int(round(c))
        for d in (1, -1, 2, -2, 3, -3, 5, -5, 10, -10):
            cand.add(ci + d)
        cand.update({ci * 2, ci // 2, ci + max(1, abs(ci) // 10), ci - max(1, abs(ci) // 10), -ci if ci else 1})
        cand.discard(ci)
    else:
        step = 10 ** (-places)
        base = round(c, places)
        for d in (1, -1, 2, -2, 5, -5, 10, -10, 20, -20):
            cand.add(round(base + d * step * (1 if abs(base) < 1 else max(1, abs(base) * 5)), places))
        cand.update({round(base * 2, places), round(base / 2, places), round(base * 1.1, places), round(base * 0.9, places)})
        cand.discard(base)
    if positive:
        cand = {v for v in cand if v > 0}
    pool = sorted(cand, key=lambda v: (abs(v - c), v))[: max(count, 8)]
    rng.shuffle(pool)
    out = []
    for v in pool:
        s = str(int(v)) if integer else f"{v:.{places}f}"
        if s not in out and s != (str(int(round(c))) if integer else f"{round(c, places):.{places}f}"):
            out.append(s)
    return out[:count]


def pick_distinct(rng: random.Random, lo: int, hi: int, k: int) -> list[int]:
    return rng.sample(range(lo, hi + 1), k)


def code_block(code: str, lang: str = "python") -> str:
    return f"```{lang}\n{code.strip()}\n```"


def md_table(headers: Sequence[str], rows: Sequence[Sequence]) -> str:
    head = "| " + " | ".join(str(h) for h in headers) + " |"
    sep = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join([head, sep, *body])
