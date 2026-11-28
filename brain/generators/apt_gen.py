"""Aptitude & Logical Reasoning generators."""
from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qtypes import GenerationError, Raw, fmt
from .registry import register


@register("apt", "Percentages")
def percentages(rng: random.Random, d: str) -> Raw:
    kind = rng.choice(["of", "change", "successive", "population"] if d != "Easy" else ["of", "change"])
    if kind == "of":
        p, n = rng.choice([5, 10, 12, 15, 20, 25, 35, 40, 45, 60]), rng.choice([40, 80, 120, 200, 240, 360, 500])
        c = Fraction(p * n, 100)
        text, wrong, why = f"What is {p}% of {n}?", [Fraction(p * n, 10), Fraction(p * n, 100) + 5, Fraction(n * (100 - p), 100), c * 2], "p% of n = p·n/100."
    elif kind == "change":
        old, p = rng.choice([200, 250, 400, 500, 800]), rng.choice([10, 15, 20, 25, 30]); up = rng.random() < 0.5
        new = Fraction(old * (100 + p if up else 100 - p), 100)
        c = new; text = f"A price of {old} is {'increased' if up else 'decreased'} by {p}%. What is the new price?"
        wrong, why = [Fraction(old * (100 - p if up else 100 + p), 100), old + p if up else old - p, Fraction(old * p, 100), new + 10], "New = old × (1 ± p/100)."
    elif kind == "successive":
        a, b = rng.choice([(10, 20), (20, 25), (10, 10), (20, 20), (30, 20), (50, 20)])
        c = Fraction(100) - Fraction(100 - a, 100) * (100 - b)
        text, wrong, why = f"Two successive discounts of {a}% and {b}% are given. What single discount (in %) is equivalent?", [a + b, abs(a - b), Fraction(a + b, 2), c + 2], "Net = 100 − (100 − a)(100 − b)/100."
    else:
        n, p = rng.choice([10000, 20000, 50000]), rng.choice([10, 20])
        c = Fraction(n * (100 + p) * (100 + p), 10000)
        text, wrong, why = f"A town of {n:,} people grows {p}% each year. What is the population after 2 years?", [n * (100 + 2 * p) // 100, Fraction(n * (100 + p), 100), n + 2 * p, c + 1000], "Apply the growth factor twice."
        return Raw(text, f"{int(c):,}", [f"{int(w):,}" for w in wrong], why, "Percentages")
    return Raw(text, fmt(c), [fmt(w) for w in wrong], why, "Percentages")


@register("apt", "Profit and Loss")
def profit_loss(rng, d):
    cp, p = rng.choice([200, 250, 400, 500, 800, 1200]), rng.choice([10, 15, 20, 25, 30])
    if rng.random() < 0.5:
        c = Fraction(cp * (100 + p), 100); text = f"An article bought for {cp} is sold at a profit of {p}%. What is the selling price?"
        wrong = [Fraction(cp * (100 - p), 100), cp + p, Fraction(cp * p, 100), c + 10]
    else:
        sp = Fraction(cp * (100 - p), 100); c = Fraction(sp * 100, 100 - p)
        text = f"An article is sold for {fmt(sp)} at a loss of {p}%. What was its cost price?"
        wrong = [Fraction(sp * (100 + p), 100), sp + p, sp * 2, c + 20]
    return Raw(text, fmt(c), [fmt(w) for w in wrong], "SP = CP(1 ± p/100); to find CP divide SP by (1 ± p/100).", "Profit and Loss")


@register("apt", "Interest")
def interest(rng, d):
    P, r, t = rng.choice([1000, 2000, 5000, 10000]), rng.choice([5, 8, 10, 12, 20]), rng.randint(2, 4)
    if rng.random() < 0.5 or d == "Easy":
        c = Fraction(P * r * t, 100); text = f"What is the simple interest on {P:,} at {r}% per annum for {t} years?"
        wrong = [P * (100 + r) ** t // 100 ** t - P, Fraction(P * r, 100), c + P, Fraction(P * r * t, 1000)]
        why = "SI = P·R·T / 100."
    else:
        c = Fraction(P * (100 + r) ** 2, 10000) - P; text = f"What is the compound interest on {P:,} at {r}% per annum for 2 years (compounded annually)?"
        wrong = [Fraction(P * r * 2, 100), c + 100, Fraction(P * (100 + r) ** 2, 10000), Fraction(P * r, 100) + c]
        why = "CI = P(1 + r/100)² − P."
    return Raw(text, fmt(c), [fmt(w) for w in wrong], why, "Interest")


@register("apt", "Time and Work")
def time_work(rng, d):
    x, y = rng.choice([(12, 6), (10, 15), (20, 30), (12, 24), (15, 10), (30, 20), (8, 8), (6, 3), (18, 9), (40, 24)])
    together = Fraction(x * y, x + y)
    if rng.random() < 0.6:
        c, text = together, f"A can finish a job in {x} days and B in {y} days. Working together, in how many days will they finish it?"
        wrong = [Fraction(x + y, 2), x + y, Fraction(x * y, abs(x - y)) if x != y else x, together + 1]
        why = "Combined rate = 1/x + 1/y."
    else:
        d_ = rng.randint(2, 4)
        done = Fraction(d_, x); c = (1 - done) * y
        text = f"A can finish a job in {x} days. After A works alone for {d_} days, B takes over and can finish the whole job in {y} days alone. How many more days does B need to finish the rest?"
        wrong = [together, Fraction(y, 2), (1 - done) * x, c + 1]
        why = "Remaining fraction × B's time for the whole job."
    return Raw(text, fmt(c), [fmt(w) for w in wrong], why, "Time and Work")


@register("apt", "Speed and Distance")
def speed_distance(rng, d):
    kind = rng.choice(["avg", "train", "meet", "time"])
    if kind == "avg":
        a, b = rng.choice([(40, 60), (30, 60), (20, 30), (60, 90), (50, 75), (24, 40)]); c = Fraction(2 * a * b, a + b)
        text, wrong, why = f"A car goes from A to B at {a} km/h and returns at {b} km/h over the same route. What is its average speed for the whole trip (km/h)?", [Fraction(a + b, 2), a + b, c + 2, Fraction(a * b, a + b)], "Average speed = total distance / total time = 2ab / (a + b)."
    elif kind == "train":
        L, v = rng.choice([100, 150, 200, 250]), rng.choice([36, 54, 72, 90])
        c = Fraction(L * 18, v * 5)
        text, wrong, why = f"A train {L} m long runs at {v} km/h. How many seconds does it take to cross a pole?", [Fraction(L, v), Fraction(L * 5, v * 18), c * 2, c + 3], "Convert km/h to m/s (× 5/18), then time = length / speed."
    elif kind == "meet":
        a, b, dist = rng.choice([(40, 60, 300), (30, 50, 240), (45, 55, 500), (20, 40, 120)])
        c = Fraction(dist, a + b)
        text, wrong, why = f"Two cars start {dist} km apart and drive towards each other at {a} km/h and {b} km/h. After how many hours do they meet?", [Fraction(dist, abs(b - a)), Fraction(dist, a), Fraction(dist, 2 * (a + b)), c + 1], "They close the gap at the sum of their speeds."
    else:
        s, t = rng.choice([40, 50, 60, 45]), rng.choice([2, 3, 4, 5])
        c = s * t; text, wrong, why = f"A bus travels at {s} km/h for {t} hours. How far does it go (km)?", [s + t, s * (t + 1), Fraction(s, t), c - s], "Distance = speed × time."
    return Raw(text, fmt(c), [fmt(w) for w in wrong], why, "Speed and Distance")


@register("apt", "Number Series")
def number_series(rng, d):
    kind = rng.choice(["ap", "gp", "square", "second", "alt"] if d != "Easy" else ["ap", "gp", "square"])
    a = rng.randint(1, 9)
    if kind == "ap":
        diff = rng.randint(2, 9); seq = [a + i * diff for i in range(5)]; c = a + 5 * diff; why = f"Common difference {diff}."
    elif kind == "gp":
        r = rng.choice([2, 3]); seq = [a * r ** i for i in range(5)]; c = a * r ** 5; why = f"Each term is multiplied by {r}."
    elif kind == "square":
        s = rng.randint(1, 4); seq = [(s + i) ** 2 for i in range(5)]; c = (s + 5) ** 2; why = "The terms are consecutive perfect squares."
    elif kind == "second":
        inc = rng.randint(1, 3); seq, v, step = [], a, 1
        for _ in range(5):
            seq.append(v); v += step * inc + 1; step += 1
        c = v; why = "The differences themselves increase by a constant amount."
    else:
        u, w = rng.randint(2, 5), rng.randint(2, 5); seq, v = [], a
        for i in range(5):
            seq.append(v); v += u if i % 2 == 0 else -w
        c = v; why = f"Alternately add {u} and subtract {w}."
    wrong = [c + 1, c - 1, c + 2, c - 2, c * 2 if kind == "gp" else c + 3]
    return Raw(f"Find the next term: {', '.join(map(str, seq))}, ?", str(c), [str(w) for w in wrong], why, "Number Series")


@register("apt", "Reasoning")
def reasoning(rng, d):
    kind = rng.choice(["clock", "coding", "direction", "ratio", "age"])
    if kind == "clock":
        h, m = rng.randint(1, 11), rng.choice([0, 10, 20, 30, 40, 50])
        ang = abs(30 * h - 5.5 * m); ang = min(ang, 360 - ang)
        c = fmt(float(ang)); text = f"What is the smaller angle between the hour and minute hands of a clock at {h}:{m:02d}?"
        wrong = [fmt(float(360 - ang)), fmt(float(abs(30 * h - 6 * m))), fmt(float(ang + 15)), fmt(float(abs(h * 30 - m)))]
        why = "Angle = |30h − 5.5m|, then take the smaller of it and 360° minus it."
        wrong = [w + "°" for w in wrong]; c += "°"
        return Raw(text, c, wrong, why, "Reasoning")
    if kind == "coding":
        k = rng.randint(1, 4); w = rng.choice(["DATA", "CODE", "BYTE", "LOOP", "TREE", "NODE"])
        sh = lambda s, n: "".join(chr((ord(ch) - 65 + n) % 26 + 65) for ch in s)  # noqa: E731
        c = sh(w, k); text = f"In a certain code every letter is replaced by the letter {k} place(s) later in the alphabet. How is {w} written?"
        wrong = [sh(w, -k), sh(w, k + 1), sh(w, k - 1), sh(w, 2 * k)]; why = f"Shift every letter forward by {k}."
        return Raw(text, c, [x for x in wrong if x != c], why, "Reasoning")
    if kind == "direction":
        a, b, n = rng.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17)]); back = rng.randint(1, 4)
        text = f"A man walks {a + back} km north, then {back} km south, then {b} km east. How far is he from his starting point (km)?"
        c = n; wrong, why = [a + b, n + 1, a + back + b, abs(a - b)], "Net north = a, east = b: distance = √(a² + b²)."
        return Raw(text, str(c), [str(w) for w in wrong], why, "Reasoning")
    if kind == "ratio":
        a, b = rng.choice([(2, 3), (3, 5), (1, 4), (3, 7), (5, 7)]); k = rng.randint(5, 20); total = (a + b) * k
        c = a * k; text = f"{total} is divided between X and Y in the ratio {a}:{b}. How much does X get?"
        wrong, why = [b * k, total // 2, a * k + k, c - k], "Each part = total / (a + b)."
        return Raw(text, str(c), [str(w) for w in wrong], why, "Reasoning")
    diff, tot = rng.randint(2, 10), 0
    younger = rng.randint(8, 30); tot = 2 * younger + diff
    c = younger + diff; text = f"A is {diff} years older than B and the sum of their ages is {tot}. How old is A?"
    wrong, why = [younger, c + 1, tot // 2, c - 2], "Let B = x; then 2x + difference = sum."
    return Raw(text, str(c), [str(w) for w in wrong], why, "Reasoning")
