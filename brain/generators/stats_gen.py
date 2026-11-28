"""Statistics & Probability generators (exact arithmetic with fractions, then rounded)."""
from __future__ import annotations

import math
import random
from collections import Counter
from fractions import Fraction
from itertools import product

from ..qtypes import Raw, fmt, md_table, num_distractors
from .registry import register


def _median(xs):
    s = sorted(xs); n = len(s)
    return Fraction(s[n // 2]) if n % 2 else Fraction(s[n // 2 - 1] + s[n // 2], 2)


@register("stats", "Descriptive Statistics")
def descriptive(rng, d):
    n = {"Easy": 5, "Medium": 7, "Hard": 8}[d]
    xs = [rng.randint(2, 30) for _ in range(n)]
    kind = rng.choice(["mean", "median", "mode", "range"]) if d == "Easy" else rng.choice(["mean", "median", "mode", "range", "iqr"])
    if kind == "mean":
        mean = Fraction(sum(xs), n)
        c = f"{float(mean):.2f}"
        wrong = [f"{float(_median(xs)):.2f}", f"{float(mean) + 1:.2f}", f"{float(mean) - 1:.2f}", f"{sum(xs) / (n - 1):.2f}"]
        text, why = f"Find the mean of the data: {xs}.", f"Mean = sum / n = {sum(xs)} / {n}."
    elif kind == "median":
        c = fmt(_median(xs)); m = _median(xs)
        wrong = [fmt(Fraction(sum(xs), n)) if Fraction(sum(xs), n).denominator == 1 else f"{sum(xs) / n:.2f}", fmt(m + 1), fmt(m - 1), str(sorted(xs)[n // 2 - 1] if n % 2 else sorted(xs)[n // 2])]
        text, why = f"Find the median of the data: {xs}.", "Sort the data; the median is the middle value (or the mean of the two middle values)."
    elif kind == "mode":
        xs = xs[:-2] + [xs[0], xs[0]]
        cnt = Counter(xs)
        best = max(cnt.values())
        modes = [k for k, v in cnt.items() if v == best]
        if len(modes) != 1:
            xs += [xs[0]]; cnt = Counter(xs); modes = [max(cnt, key=cnt.get)]
        c = str(modes[0])
        wrong = [str(v) for v in sorted(set(xs)) if v != modes[0]][:3] + [str(int(sum(xs) / len(xs)))]
        text, why = f"Find the mode of the data: {xs}.", "The mode is the most frequent value."
    elif kind == "range":
        c = str(max(xs) - min(xs))
        wrong = [str(max(xs)), str(min(xs)), str(max(xs) - min(xs) + 1), str(max(xs) + min(xs))]
        text, why = f"Find the range of the data: {xs}.", "Range = maximum − minimum."
    else:
        s = sorted(xs); h = len(s) // 2
        lo, hi = s[:h], s[h + (len(s) % 2):]
        q1, q3 = _median(lo), _median(hi)
        c = fmt(q3 - q1)
        wrong = [fmt(q3), fmt(q1), fmt(_median(s)), fmt(q3 - q1 + 1), fmt(max(s) - min(s))]
        text, why = f"Find the interquartile range (IQR) of {xs}. (Q1 and Q3 are the medians of the lower and upper halves, excluding the median when n is odd.)", "IQR = Q3 − Q1."
    return Raw(text, c, wrong, why, "Descriptive Statistics")


@register("stats", "Descriptive Statistics", ("Medium", "Hard"))
def variance_std(rng, d):
    n = rng.choice([4, 5])
    xs = [rng.randint(1, 12) for _ in range(n)]
    mean = Fraction(sum(xs), n)
    ss = sum((Fraction(x) - mean) ** 2 for x in xs)
    pop, samp = ss / n, ss / (n - 1)
    want_sample = rng.random() < 0.5
    ans = samp if want_sample else pop
    other = pop if want_sample else samp
    c = f"{float(ans):.2f}"
    wrong = [f"{float(other):.2f}", f"{math.sqrt(float(ans)):.2f}", f"{float(ss):.2f}", f"{float(ans) + 1:.2f}"]
    kind = "sample variance (divide by n − 1)" if want_sample else "population variance (divide by n)"
    return Raw(f"Compute the {kind} of the data {xs}.", c, wrong, f"Mean = {float(mean):.2f}; sum of squared deviations = {float(ss):.2f}.", "Descriptive Statistics")


@register("stats", "Probability")
def dice_prob(rng, d):
    kind = rng.choice(["sum", "two_conditions", "cards", "balls"])
    if kind == "sum":
        t = rng.randint(3, 11)
        fav = sum(1 for a, b in product(range(1, 7), repeat=2) if a + b == t)
        c = Fraction(fav, 36)
        text = f"Two fair dice are rolled. What is the probability that the sum is {t}?"
        wrong = [Fraction(fav + 1, 36), Fraction(max(fav - 1, 1), 36), Fraction(1, 6), Fraction(fav, 12)]
        why = f"{fav} of the 36 equally likely outcomes give a sum of {t}."
    elif kind == "two_conditions":
        k = rng.randint(2, 5)
        fav = sum(1 for a, b in product(range(1, 7), repeat=2) if a + b >= 7 + k - 2)
        c = Fraction(fav, 36)
        text = f"Two fair dice are rolled. What is the probability that the sum is at least {7 + k - 2}?"
        wrong = [Fraction(fav + 2, 36), Fraction(fav - 1, 36) if fav > 1 else Fraction(1, 36), Fraction(36 - fav, 36), Fraction(1, 6)]
        why = f"Count outcomes with sum ≥ {7 + k - 2}: {fav} of 36."
    elif kind == "cards":
        suit = rng.choice(["heart", "face card", "ace", "king of any suit"])
        favs = {"heart": 13, "face card": 12, "ace": 4, "king of any suit": 4}[suit]
        c = Fraction(favs, 52)
        text = f"One card is drawn from a standard 52-card deck. What is the probability that it is a {suit}?"
        wrong = [Fraction(favs + 1, 52), Fraction(favs, 51), Fraction(favs, 13), Fraction(1, 4) if favs != 13 else Fraction(1, 13)]
        why = f"There are {favs} such cards out of 52."
    else:
        r, b = rng.randint(2, 6), rng.randint(2, 6)
        c = Fraction(r * (r - 1), (r + b) * (r + b - 1))
        text = f"A bag has {r} red and {b} blue balls. Two balls are drawn without replacement. What is the probability that both are red?"
        wrong = [Fraction(r, r + b) ** 2, Fraction(r, r + b), Fraction(r * b, (r + b) * (r + b - 1)), Fraction(r * (r - 1), (r + b) ** 2)]
        why = f"P = {r}/{r + b} × {r - 1}/{r + b - 1}."
    return Raw(text, fmt(c), [fmt(w) for w in wrong], why, "Probability")


@register("stats", "Combinatorics")
def combinatorics(rng, d):
    n = rng.randint(5, 10); r = rng.randint(2, min(4, n - 1))
    kind = rng.choice(["comb", "perm", "committee", "word"])
    if kind == "comb":
        c, text = math.comb(n, r), f"Compute C({n}, {r}) (the number of ways to choose {r} items from {n})."
        wrong = [math.perm(n, r), math.comb(n, r - 1), math.comb(n + 1, r), n * r]
    elif kind == "perm":
        c, text = math.perm(n, r), f"In how many ways can {r} different prizes be given to {n} people, one prize per person?"
        wrong = [math.comb(n, r), n ** r, math.factorial(n), math.perm(n, r - 1)]
    elif kind == "committee":
        m, w = rng.randint(4, 7), rng.randint(3, 6)
        c, text = math.comb(m, 2) * math.comb(w, 2), f"A committee needs 2 men and 2 women chosen from {m} men and {w} women. How many committees are possible?"
        wrong = [math.comb(m + w, 4), math.comb(m, 2) + math.comb(w, 2), m * w * 4, math.comb(m, 2) * w]
    else:
        word = rng.choice(["LEVEL", "BANANA", "DATA", "STATISTICS", "SCIENCE"])
        from collections import Counter as C
        c = math.factorial(len(word))
        for v in C(word).values():
            c //= math.factorial(v)
        text = f"How many distinct arrangements are there of the letters of the word {word}?"
        wrong = [math.factorial(len(word)), math.factorial(len(word)) // 2, c * 2, c + len(word)]
    return Raw(text, str(c), [str(w) for w in wrong], "Use C(n, r) = n!/(r!(n−r)!) when order does not matter and P(n, r) = n!/(n−r)! when it does; divide by repeats for repeated letters.", "Combinatorics")


@register("stats", "Probability", ("Medium", "Hard"))
def conditional_prob(rng, d):
    a, b, c_, d_ = (rng.randint(5, 30) for _ in range(4))
    total = a + b + c_ + d_
    kind = rng.choice(["cond", "joint", "marginal"])
    table = md_table(["", "Passed", "Failed"], [["Studied", a, b], ["Did not study", c_, d_]])
    if kind == "cond":
        ans, text = Fraction(a, a + b), "A student is chosen at random from those who studied. What is the probability that the student passed?"
        wrong = [Fraction(a, total), Fraction(a, a + c_), Fraction(b, a + b), Fraction(a + c_, total)]
    elif kind == "joint":
        ans, text = Fraction(a, total), "A student is chosen at random from all students. What is the probability that the student studied AND passed?"
        wrong = [Fraction(a, a + b), Fraction(a, a + c_), Fraction(a + b, total), Fraction(d_, total)]
    else:
        ans, text = Fraction(a + c_, total), "A student is chosen at random from all students. What is the probability that the student passed?"
        wrong = [Fraction(a, a + c_), Fraction(a, total), Fraction(a + b, total), Fraction(c_, total)]
    return Raw(f"{table}\n\n{text}", fmt(ans), [fmt(w) for w in wrong], "Count favourable cases over the right denominator (the whole table, or only the given row/column).", "Probability")


@register("stats", "Bayes Theorem", ("Medium", "Hard"))
def bayes(rng, d):
    pa = rng.choice([20, 30, 40, 50, 60])
    da, db = rng.choice([2, 5, 10]), rng.choice([1, 4, 8])
    p_a = Fraction(pa, 100); p_b = 1 - p_a
    pd_a, pd_b = Fraction(da, 100), Fraction(db, 100)
    pd = p_a * pd_a + p_b * pd_b
    post = p_a * pd_a / pd
    c = f"{float(post):.3f}"
    wrong = [f"{float(p_a * pd_a):.3f}", f"{float(pd):.3f}", f"{float(p_b * pd_b / pd):.3f}", f"{float(p_a):.3f}"]
    return Raw(f"Machine A makes {pa}% of the items and Machine B makes the rest. {da}% of A's items are defective and {db}% of B's items are defective. "
               f"An item is picked at random and found defective. What is the probability that it came from Machine A?", c, wrong,
               "Bayes: P(A | D) = P(D | A)·P(A) / [P(D | A)·P(A) + P(D | B)·P(B)].", "Bayes Theorem")


@register("stats", "Distributions")
def distributions(rng, d):
    kind = rng.choice(["binom", "expect", "zscore", "binom_mean"])
    if kind == "binom":
        n, k = rng.randint(3, 6), rng.randint(1, 3)
        p = Fraction(1, rng.choice([2, 3, 4]))
        pr = math.comb(n, k) * p ** k * (1 - p) ** (n - k)
        c = f"{float(pr):.4f}"
        wrong = [f"{float(math.comb(n, k) * p ** k):.4f}", f"{float(p ** k * (1 - p) ** (n - k)):.4f}", f"{float(1 - pr):.4f}", f"{float(math.comb(n, k + 1) * p ** (k + 1) * (1 - p) ** (n - k - 1)):.4f}"]
        text, why = f"A trial succeeds with probability {fmt(p)}. In {n} independent trials, what is the probability of exactly {k} successes?", "Binomial: C(n,k)·pᵏ·(1−p)ⁿ⁻ᵏ."
    elif kind == "expect":
        vals = [1, 2, 3, 4]; w = rng.sample(range(1, 6), 4); tot = sum(w)
        e = Fraction(sum(v * x for v, x in zip(vals, w)), tot)
        rows = [[v, fmt(Fraction(x, tot))] for v, x in zip(vals, w)]
        text = f"A random variable X has this distribution:\n\n{md_table(['x', 'P(X = x)'], rows)}\n\nWhat is E[X]?"
        c = fmt(e) if e.denominator == 1 else f"{float(e):.2f}"
        wrong = [f"{float(e) + 0.5:.2f}", f"{float(e) - 0.5:.2f}", "2.50", f"{sum(vals) / 4 + 0.1:.2f}"]
        why = "E[X] = Σ x·P(X = x)."
    elif kind == "zscore":
        mu, sg = rng.randint(50, 80), rng.choice([2, 4, 5, 10])
        x = mu + rng.choice([-2, -1, 1, 2, 3]) * sg
        z = Fraction(x - mu, sg)
        c = fmt(z)
        wrong = [fmt(-z), fmt(Fraction(x - mu, sg ** 2)), fmt(Fraction(mu - x, sg) * 2), fmt(Fraction(x, sg))]
        text, why = f"Exam scores have mean {mu} and standard deviation {sg}. What is the z-score of a student who scored {x}?", "z = (x − μ) / σ."
    else:
        n, p = rng.choice([10, 20, 40, 50]), rng.choice([Fraction(1, 2), Fraction(1, 4), Fraction(1, 5)])
        c = fmt(n * p)
        wrong = [fmt(n * p * (1 - p)), fmt(n * (1 - p)), fmt(p), fmt(n + p)]
        text, why = f"X ~ Binomial(n = {n}, p = {fmt(p)}). What is E[X]?", "The mean of a binomial distribution is n·p."
    return Raw(text, c, wrong, why, "Distributions")


@register("stats", "Regression", ("Medium", "Hard"))
def regression_slope(rng, d):
    n = rng.choice([3, 4])
    xs = list(range(1, n + 1))
    m = rng.randint(1, 4); b0 = rng.randint(0, 5)
    ys = [m * x + b0 + rng.choice([0, 0, 1, -1]) for x in xs]
    mx, my = Fraction(sum(xs), n), Fraction(sum(ys), n)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys)); sxx = sum((x - mx) ** 2 for x in xs)
    slope = sxy / sxx
    c = f"{float(slope):.2f}"
    wrong = [f"{float(my - slope * mx):.2f}", f"{float(slope + 1):.2f}", f"{float(sxy):.2f}", f"{float(sxy / n):.2f}"]
    pts = ", ".join(f"({x}, {y})" for x, y in zip(xs, ys))
    return Raw(f"For the data points {pts}, what is the least-squares regression slope b₁?", c, wrong, "b₁ = Σ(x − x̄)(y − ȳ) / Σ(x − x̄)².", "Regression")
