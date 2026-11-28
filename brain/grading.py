"""Scoring, pass criteria and grades."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence

from . import config
from .qtypes import Question


@dataclass
class Result:
    correct: int
    total: int
    percent: float
    passed: bool
    grade: str
    remark: str
    per_topic: dict[str, tuple[int, int]] = field(default_factory=dict)   # topic -> (correct, total)
    unanswered: int = 0


def grade_for(percent: float) -> tuple[str, str]:
    """(grade, remark) for a passing percentage; ("", "Not passed") below the pass mark."""
    if percent < config.PASS_PERCENT:
        return "", "Not passed"
    for minimum, grade, remark in config.GRADES:
        if percent >= minimum:
            return grade, remark
    return config.GRADES[-1][1], config.GRADES[-1][2]


def evaluate(questions: Sequence[Question], answers: dict[int, Optional[int]]) -> Result:
    """``answers`` maps question index -> chosen option index (None / missing = unanswered, scores 0)."""
    total = len(questions)
    correct, unanswered = 0, 0
    per_topic: dict[str, list[int]] = {}
    for i, q in enumerate(questions):
        chosen = answers.get(i)
        ok = chosen is not None and chosen == q.answer_index
        unanswered += chosen is None
        correct += ok
        rec = per_topic.setdefault(q.topic, [0, 0])
        rec[0] += int(ok); rec[1] += 1
    percent = round(correct / total * 100, 2) if total else 0.0
    grade, remark = grade_for(percent)
    return Result(correct, total, percent, percent >= config.PASS_PERCENT, grade, remark, {k: (v[0], v[1]) for k, v in per_topic.items()}, unanswered)
