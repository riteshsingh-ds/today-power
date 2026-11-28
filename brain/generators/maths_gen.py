"""Engineering Mathematics generators: linear algebra, calculus, discrete maths, series."""
from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qtypes import Raw, fmt
from .registry import register


def _det3(m):
    return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))


def _fmt_matrix(m):
    return "[" + "; ".join(" ".join(str(v) for v in row) for row in m) + "]"


@register("maths", "Linear Algebra")
def determinant(rng: random.Random, d: str) -> Raw:
    if d == "Easy" or rng.random() < 0.35:
        m = [[rng.randint(-5, 9) for _ in range(2)] for _ in range(2)]
        val = m[0][0] * m[1][1] - m[0][1] * m[1][0]
        wrong = [m[0][0] * m[1][1] + m[0][1] * m[1][0], m[0][0] * m[1][0] - m[0][1] * m[1][1], m[0][1] * m[1][0] - m[0][0] * m[1][1], val + 1]
        why = "det = ad − bc."
    else:
        m = [[rng.randint(-3, 6) for _ in range(3)] for _ in range(3)]
        val = _det3(m)
        t = [list(r) for r in zip(*m)]
        wrong = [val + 1, -val if val else 3, m[0][0] * m[1][1] * m[2][2], sum(m[i][i] for i in range(3)), val - 2, _det3(t) + 1]
        why = "Expand along the first row (cofactor expansion)."
    return Raw(f"Find the determinant of the matrix {_fmt_matrix(m)} (rows separated by semicolons).", str(val), [str(w) for w in wrong], why, "Linear Algebra")


@register("maths", "Linear Algebra")
def matrix_product(rng, d):
    A = [[rng.randint(0, 5) for _ in range(2)] for _ in range(2)]
    B = [[rng.randint(0, 5) for _ in range(2)] for _ in range(2)]
    P = [[sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
    i, j = rng.randint(0, 1), rng.randint(0, 1)
    if rng.random() < 0.5:
        val, text = P[i][j], f"If A = {_fmt_matrix(A)} and B = {_fmt_matrix(B)}, what is the entry in row {i + 1}, column {j + 1} of AB?"
        Q = [[sum(B[i2][k] * A[k][j2] for k in range(2)) for j2 in range(2)] for i2 in range(2)]
        wrong = [Q[i][j], A[i][j] * B[i][j], P[1 - i][j], P[i][1 - j], val + 1]
        why = "Entry (i, j) of AB is (row i of A) · (column j of B)."
    else:
        val, text = P[0][0] + P[1][1], f"If A = {_fmt_matrix(A)} and B = {_fmt_matrix(B)}, what is the trace of AB?"
        wrong = [P[0][1] + P[1][0], sum(A[i2][i2] * B[i2][i2] for i2 in range(2)), val + 2, sum(map(sum, P))]
        why = "Trace = sum of the diagonal entries of the product."
    return Raw(text, str(val), [str(w) for w in wrong], why, "Linear Algebra")


@register("maths", "Linear Algebra", ("Medium", "Hard"))
def eigenvalues(rng, d):
    l1, l2 = rng.sample(range(-3, 8), 2)
    A = [[2 * l1 - l2, l2 - l1], [2 * l1 - 2 * l2, 2 * l2 - l1]]
    big = max(l1, l2)
    kind = rng.choice(["larger", "sum", "product"])
    if kind == "larger":
        val, text = big, f"What is the larger eigenvalue of {_fmt_matrix(A)}?"
        wrong = [min(l1, l2), l1 + l2, l1 * l2, big + 1]
    elif kind == "sum":
        val, text = l1 + l2, f"What is the sum of the eigenvalues of {_fmt_matrix(A)}?"
        wrong = [l1 * l2, A[0][0], A[0][1] + A[1][0], l1 + l2 + 1]
    else:
        val, text = l1 * l2, f"What is the product of the eigenvalues of {_fmt_matrix(A)}?"
        wrong = [l1 + l2, A[0][0] * A[1][1], A[0][1] * A[1][0], l1 * l2 + 1]
    return Raw(text, str(val), [str(w) for w in wrong], "Sum of eigenvalues = trace; product = determinant; solve λ² − (trace)λ + det = 0.", "Linear Algebra")


@register("maths", "Linear Algebra", ("Easy", "Medium"))
def vectors(rng, d):
    u = [rng.randint(-4, 6) for _ in range(3)]; v = [rng.randint(-4, 6) for _ in range(3)]
    if rng.random() < 0.6:
        val = sum(a * b for a, b in zip(u, v))
        wrong = [u[0] * v[0] + u[1] * v[1], sum(a + b for a, b in zip(u, v)), val + 2, -val if val else 1]
        text, why = f"Find the dot product of u = {tuple(u)} and v = {tuple(v)}.", "Multiply matching components and add."
    else:
        a, b, c, n = rng.choice([(1, 2, 2, 3), (2, 3, 6, 7), (2, 6, 9, 11), (4, 4, 7, 9), (3, 4, 12, 13)])
        val, text, why = n, f"What is the magnitude (length) of the vector ({a}, {b}, {c})?", "√(a² + b² + c²)."
        wrong = [a + b + c, n + 1, a * a + b * b + c * c, n - 1]
    return Raw(text, str(val), [str(w) for w in wrong], why, "Linear Algebra")


@register("maths", "Calculus")
def derivative(rng, d):
    a, b, c0, e = rng.randint(1, 4), rng.randint(-4, 5), rng.randint(-5, 6), rng.randint(0, 9)
    x0 = rng.randint(1, 4)
    if d == "Easy":
        text = f"If f(x) = {a}x² + {b}x + {e}, find f′({x0})."
        val = 2 * a * x0 + b; wrong = [a * x0 * x0 + b * x0 + e, 2 * a * x0, 2 * a * x0 + b + e, a * x0 + b]
    else:
        text = f"If f(x) = {a}x³ + {b}x² + {c0}x + {e}, find f′({x0})."
        val = 3 * a * x0 ** 2 + 2 * b * x0 + c0
        wrong = [a * x0 ** 3 + b * x0 ** 2 + c0 * x0 + e, 3 * a * x0 ** 2 + 2 * b * x0, 2 * a * x0 ** 2 + 2 * b * x0 + c0, 3 * a * x0 ** 2 + b * x0 + c0]
    return Raw(text, str(val), [str(w) for w in wrong], "Differentiate term by term with the power rule, then substitute.", "Calculus")


@register("maths", "Calculus", ("Medium", "Hard"))
def integral(rng, d):
    a, b, c0, up = 3 * rng.randint(1, 3), 2 * rng.randint(1, 4), rng.randint(0, 5), rng.randint(1, 3)
    val = (a // 3) * up ** 3 + (b // 2) * up ** 2 + c0 * up
    wrong = [a * up ** 2 + b * up + c0, val + up, (a // 3) * up ** 3 + (b // 2) * up ** 2, val - up]
    return Raw(f"Evaluate the definite integral of {a}x² + {b}x + {c0} from x = 0 to x = {up}.", str(val), [str(w) for w in wrong],
               "∫(ax² + bx + c) dx = ax³/3 + bx²/2 + cx; evaluate at the limits.", "Calculus")


@register("maths", "Calculus")
def limits(rng, d):
    a = rng.randint(2, 7)
    if rng.random() < 0.5:
        val, text = 2 * a, f"Evaluate the limit of (x² − {a * a}) / (x − {a}) as x → {a}."
        wrong = [a, a * a, 0, 2 * a + 1]
    else:
        val, text = 3 * a * a, f"Evaluate the limit of (x³ − {a ** 3}) / (x − {a}) as x → {a}."
        wrong = [a * a, 3 * a, a ** 3, 3 * a * a + a]
    return Raw(text, str(val), [str(w) for w in wrong], "Factor the numerator and cancel (x − a); then substitute.", "Calculus")


@register("maths", "Discrete Mathematics")
def discrete(rng, d):
    kind = rng.choice(["subsets", "relations", "functions", "handshake", "modpow", "gcd", "pigeon", "inclusion"])
    if kind == "subsets":
        n = rng.randint(3, 8); val, text = 2 ** n, f"How many subsets does a set with {n} elements have?"; wrong = [n * n, 2 * n, 2 ** n - 1, 2 ** (n - 1)]
    elif kind == "relations":
        n = rng.randint(2, 4); val, text = 2 ** (n * n), f"How many different binary relations can be defined on a set with {n} elements?"; wrong = [n * n, 2 ** n, 2 ** (n * n) - 1, n ** n]
    elif kind == "functions":
        m, n = rng.randint(2, 4), rng.randint(2, 5); val, text = n ** m, f"How many functions are there from a set of {m} elements to a set of {n} elements?"; wrong = [m ** n, m * n, n * m + 1, math.perm(n, m) if n >= m else m + n]
    elif kind == "handshake":
        n = rng.randint(5, 14); val, text = n * (n - 1) // 2, f"{n} people each shake hands once with every other person. How many handshakes occur?"; wrong = [n * (n - 1), n * n, n - 1, n * (n + 1) // 2]
    elif kind == "modpow":
        a, b, m = rng.randint(2, 9), rng.randint(5, 20), rng.choice([5, 7, 11, 13]); val, text = pow(a, b, m), f"Compute {a}^{b} mod {m}."; wrong = [(a * b) % m, (a ** 2) % m, (pow(a, b, m) + 1) % m, (pow(a, b, m) + 2) % m]
    elif kind == "gcd":
        g = rng.randint(2, 9); x, y = g * rng.randint(2, 9), g * rng.randint(2, 9)
        if rng.random() < 0.5:
            val, text, wrong = math.gcd(x, y), f"Find gcd({x}, {y}).", [x * y // math.gcd(x, y), min(x, y), math.gcd(x, y) * 2, 1]
        else:
            val, text, wrong = x * y // math.gcd(x, y), f"Find lcm({x}, {y}).", [math.gcd(x, y), x * y, x + y, max(x, y) * 2]
    elif kind == "pigeon":
        c = rng.randint(3, 8); val, text = c + 1, f"A drawer has socks of {c} different colours. What is the minimum number of socks you must draw (without looking) to guarantee a matching pair?"; wrong = [c, 2 * c, c + 2, c - 1]
    else:
        a, b, both = rng.randint(20, 50), rng.randint(20, 50), rng.randint(5, 15); val, text = a + b - both, f"In a class, {a} students like Python, {b} like SQL and {both} like both. How many like at least one?"; wrong = [a + b, a + b + both, a - both, a + b - 2 * both]
    return Raw(text, str(val), [str(w) for w in wrong if w != val], {"subsets": "2ⁿ subsets.", "relations": "A relation is any subset of A×A: 2^(n²).", "functions": "Each of the m inputs has n choices: nᵐ.",
               "handshake": "Choose 2 people: C(n, 2).", "modpow": "Use repeated squaring or the cycle of powers modulo m.", "gcd": "Use the Euclidean algorithm; lcm = x·y / gcd.", "pigeon": "Worst case: one sock of each colour, then the next one makes a pair.",
               "inclusion": "|A ∪ B| = |A| + |B| − |A ∩ B|."}[kind], "Discrete Mathematics")


@register("maths", "Series")
def series(rng, d):
    kind = rng.choice(["ap_term", "ap_sum", "gp_sum", "sq_sum"])
    if kind == "ap_term":
        a, diff, n = rng.randint(1, 9), rng.randint(2, 6), rng.randint(8, 20); val = a + (n - 1) * diff
        text, wrong = f"Find the {n}th term of the arithmetic progression starting {a}, {a + diff}, {a + 2 * diff}, …", [a + n * diff, a + (n - 2) * diff, a * n, val + diff]
        why = "aₙ = a + (n − 1)d."
    elif kind == "ap_sum":
        a, diff, n = rng.randint(1, 9), rng.randint(2, 6), rng.randint(5, 15); val = n * (2 * a + (n - 1) * diff) // 2
        text, wrong = f"Find the sum of the first {n} terms of the AP with first term {a} and common difference {diff}.", [n * (a + (n - 1) * diff), n * (2 * a + n * diff) // 2, val + n, val - a]
        why = "Sₙ = n/2 · [2a + (n − 1)d]."
    elif kind == "gp_sum":
        a, r, n = rng.randint(1, 4), rng.choice([2, 3]), rng.randint(3, 6); val = a * (r ** n - 1) // (r - 1)
        text, wrong = f"Find the sum of the first {n} terms of the GP {a}, {a * r}, {a * r * r}, …", [a * r ** n, a * (r ** (n + 1) - 1) // (r - 1), a * (r ** n - 1), val - a]
        why = "Sₙ = a(rⁿ − 1)/(r − 1)."
    else:
        n = rng.randint(4, 12); val = n * (n + 1) * (2 * n + 1) // 6
        text, wrong = f"Find 1² + 2² + … + {n}².", [n * (n + 1) // 2, (n * (n + 1) // 2) ** 2, n * n, val + n]
        why = "Σk² = n(n+1)(2n+1)/6."
    return Raw(text, str(val), [str(w) for w in wrong], why, "Series")
