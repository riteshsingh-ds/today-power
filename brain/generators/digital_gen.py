"""Digital Logic & Computer Organization generators."""
from __future__ import annotations

import itertools
import math
import random
from fractions import Fraction

from ..qtypes import Raw, fmt
from .registry import register


@register("digital", "Number Systems")
def base_conversion(rng: random.Random, d: str) -> Raw:
    n = rng.randint(10, 255)
    kind = rng.choice(["d2b", "b2d", "d2h", "h2d", "d2o"] if d != "Easy" else ["d2b", "b2d"])
    flip = lambda s, i: s[:i] + ("1" if s[i] == "0" else "0") + s[i + 1:]  # noqa: E731
    if kind == "d2b":
        c = format(n, "b"); text = f"Convert decimal {n} to binary."
        wrong = [flip(c, i) for i in range(len(c))]
    elif kind == "b2d":
        b = format(n, "b"); c = str(n); text = f"Convert binary {b} to decimal."
        wrong = [str(int(flip(b, i), 2)) for i in range(len(b))]
    elif kind == "d2h":
        c = format(n, "X"); text = f"Convert decimal {n} to hexadecimal."
        wrong = [format(n + k, "X") for k in (1, -1, 16, -16)]
    elif kind == "h2d":
        h = format(n, "X"); c = str(n); text = f"Convert hexadecimal {h} to decimal."
        wrong = [str(n + k) for k in (1, -1, 16, -16)] + [str(int(h[::-1], 16))]
    else:
        c = format(n, "o"); text = f"Convert decimal {n} to octal."
        wrong = [format(n + k, "o") for k in (1, -1, 8, -8)]
    return Raw(text, c, [w for w in wrong if w != c], "Repeated division by the base (or sum of place values) gives the conversion.", "Number Systems")


@register("digital", "Number Systems")
def twos_complement(rng, d):
    bits = rng.choice([4, 6, 8])
    kind = rng.choice(["rep", "range", "decode"])
    if kind == "rep":
        n = rng.randint(1, 2 ** (bits - 1) - 1); c = format((-n) % (2 ** bits), f"0{bits}b")
        text = f"What is the {bits}-bit two's complement representation of −{n}?"
        pos = format(n, f"0{bits}b"); inv = "".join("1" if ch == "0" else "0" for ch in pos)
        wrong, why = [inv, "1" + pos[1:], format((-n) % (2 ** bits) ^ 1, f"0{bits}b"), pos], "Invert all bits of the positive number and add 1."
    elif kind == "range":
        c = f"{-2 ** (bits - 1)} to {2 ** (bits - 1) - 1}"; text = f"What is the range of integers representable in {bits}-bit two's complement?"
        wrong, why = [f"{-2 ** (bits - 1) + 1} to {2 ** (bits - 1) - 1}", f"0 to {2 ** bits - 1}", f"{-2 ** bits} to {2 ** bits - 1}", f"{-2 ** (bits - 1)} to {2 ** (bits - 1)}"], "n bits: −2^(n−1) … 2^(n−1) − 1."
    else:
        v = rng.randint(-2 ** (bits - 1), -1); b = format(v % (2 ** bits), f"0{bits}b"); c = str(v)
        text, why = f"What decimal value does the {bits}-bit two's complement number {b} represent?", "If the leading bit is 1, subtract 2^n from the unsigned value."
        wrong = [str(int(b, 2)), str(-(int(b, 2) - 2 ** (bits - 1))), str(v + 1), str(v - 1)]
    return Raw(text, c, wrong, why, "Number Systems")


@register("digital", "Boolean Logic")
def boolean_eval(rng, d):
    exprs = {
        "Easy": [("(A AND B) OR C", lambda a, b, c: (a and b) or c), ("A OR (NOT B)", lambda a, b, c: a or (not b)), ("A AND (B OR C)", lambda a, b, c: a and (b or c))],
        "Medium": [("(A XOR B) AND C", lambda a, b, c: (a ^ b) and c), ("NOT (A AND B) OR C", lambda a, b, c: (not (a and b)) or c), ("(A OR B) AND (NOT C)", lambda a, b, c: (a or b) and not c)],
        "Hard": [("(A XOR B) XOR C", lambda a, b, c: (a ^ b) ^ c), ("NOT (A OR B) OR (B AND C)", lambda a, b, c: (not (a or b)) or (b and c)), ("(A AND NOT B) OR (NOT A AND B AND C)", lambda a, b, c: (a and not b) or ((not a) and b and c))],
    }[d]
    text_e, fn = rng.choice(exprs)
    c = sum(1 for a, b, cc in itertools.product([False, True], repeat=3) if fn(a, b, cc))
    others = [sum(1 for a, b, cc in itertools.product([False, True], repeat=3) if f(a, b, cc)) for _, f in exprs if f is not fn]
    wrong = others + [c + 1, 8 - c, c - 1 if c > 1 else c + 2]
    return Raw(f"For how many of the 8 input combinations of (A, B, C) does the expression `{text_e}` evaluate to 1?", str(c), [str(w) for w in wrong if w != c], "Evaluate the expression for every row of the truth table and count the 1s.", "Boolean Logic")


@register("digital", "Boolean Logic")
def logic_design(rng, d):
    kind = rng.choice(["rows", "functions", "mux", "decoder", "flipflops"])
    if kind == "rows":
        n = rng.randint(2, 6); c, text, wrong, why = 2 ** n, f"How many rows does the truth table of a function of {n} variables have?", [n * n, 2 * n, 2 ** n - 1, 2 ** (n + 1)], "Each variable doubles the rows: 2ⁿ."
    elif kind == "functions":
        n = rng.randint(1, 3); c, text, wrong, why = 2 ** (2 ** n), f"How many different Boolean functions of {n} variable(s) exist?", [2 ** n, n ** 2, 2 ** (2 ** n) - 1, 2 ** (2 ** (n + 1))], "There are 2ⁿ rows and each output can be 0 or 1: 2^(2ⁿ)."
    elif kind == "mux":
        k = rng.randint(2, 5); c, text, wrong, why = k, f"How many select lines does a {2 ** k}:1 multiplexer have?", [2 ** k, k + 1, k - 1, 2 ** k - 1], "2^k inputs need k select lines."
    elif kind == "decoder":
        k = rng.randint(2, 5); c, text, wrong, why = 2 ** k, f"How many output lines does a {k}-to-{2 ** k} decoder have?", [k, 2 * k, 2 ** k - 1, 2 ** (k + 1)], "A k-input decoder activates one of 2^k outputs."
    else:
        mod = rng.choice([5, 6, 10, 12, 16, 20, 60]); c = math.ceil(math.log2(mod))
        text, wrong, why = f"What is the minimum number of flip-flops needed to build a mod-{mod} counter?", [c + 1, c - 1, mod, mod // 2], "Need 2^n ≥ mod: n = ⌈log₂ mod⌉."
    return Raw(text, str(c), [str(w) for w in wrong], why, "Boolean Logic")


@register("digital", "Memory")
def memory_org(rng, d):
    kind = rng.choice(["addr_lines", "capacity", "words"])
    if kind == "addr_lines":
        kb = rng.choice([1, 2, 4, 8, 16, 32, 64]); c = int(math.log2(kb * 1024))
        text, wrong, why = f"How many address lines are needed to address {kb} KB of byte-addressable memory?", [c + 1, c - 1, kb, c + 3], f"{kb} KB = {kb * 1024} bytes = 2^{c}."
    elif kind == "capacity":
        a, w = rng.randint(8, 14), rng.choice([8, 16, 32]); c = f"{2 ** a * w // 8 // 1024} KB" if 2 ** a * w // 8 >= 1024 else f"{2 ** a * w // 8} bytes"
        text, why = f"A memory has {a} address lines and a {w}-bit data bus (one word per address). What is its capacity?", "Capacity = 2^address-lines × word size."
        alt = lambda aa, ww: (f"{2 ** aa * ww // 8 // 1024} KB" if 2 ** aa * ww // 8 >= 1024 else f"{2 ** aa * ww // 8} bytes")  # noqa: E731
        wrong = [alt(a + 1, w), alt(a - 1, w), alt(a, w * 2), alt(a, w // 2 if w > 8 else 16)]
        wrong = [x for x in wrong if x != c]
    else:
        a, w = rng.randint(10, 16), rng.choice([8, 16]); c = 2 ** a
        text, wrong, why = f"How many words can be addressed with {a} address lines?", [a * a, 2 * a, 2 ** a - 1, 2 ** (a + 1)], "2^a distinct addresses."
    return Raw(text, str(c), [str(w) for w in wrong], why, "Memory")


@register("digital", "Cache")
def cache_amat(rng, d):
    h = rng.choice([Fraction(8, 10), Fraction(9, 10), Fraction(95, 100), Fraction(75, 100)])
    tc, tm = rng.choice([1, 2, 5, 10]), rng.choice([50, 100, 200])
    amat = h * tc + (1 - h) * (tc + tm)
    c = f"{float(amat):.2f} ns"
    text = f"A cache has hit ratio {fmt(h)}, cache access time {tc} ns and main-memory access time {tm} ns (a miss pays the cache time plus the memory time). What is the average memory access time?"
    wrong = [f"{float(h * tc + (1 - h) * tm):.2f} ns", f"{float(tc + tm):.2f} ns", f"{float((1 - h) * (tc + tm)):.2f} ns", f"{float(amat + 5):.2f} ns"]
    return Raw(text, c, wrong, "AMAT = h·t_cache + (1 − h)·(t_cache + t_memory).", "Cache")


@register("digital", "Pipelining")
def pipeline(rng, d):
    k, n = rng.randint(3, 6), rng.choice([10, 20, 50, 100])
    cycles = k + n - 1
    kind = rng.choice(["cycles", "speedup"])
    if kind == "cycles":
        c, text, wrong, why = cycles, f"A {k}-stage pipeline (1 cycle per stage, no stalls) executes {n} instructions. How many cycles does it take?", [n * k, n, cycles + 1, n + k], "Fill time k plus one completion per cycle: k + n − 1."
    else:
        c = f"{n * k / cycles:.2f}"
        text, why = f"A {k}-stage pipeline (equal stage times, no stalls) runs {n} instructions. What is the speedup over a non-pipelined processor (2 decimals)?", "Speedup = n·k / (k + n − 1)."
        wrong = [f"{float(k):.2f}", f"{n * k / (cycles + 1):.2f}", f"{n / cycles:.2f}", f"{(n * k) / n:.2f}"]
        wrong = [w for w in wrong if w != c]
    return Raw(text, str(c), [str(w) for w in wrong], why, "Pipelining")


@register("digital", "Number Systems", ("Medium", "Hard"))
def binary_add(rng, d):
    bits = rng.choice([5, 6]); a, b = rng.randint(5, 2 ** bits - 1), rng.randint(5, 2 ** bits - 1)
    c = format(a + b, "b")
    text = f"Add the binary numbers {format(a, f'0{bits}b')} and {format(b, f'0{bits}b')}. What is the result in binary?"
    flip = lambda s, i: s[:i] + ("1" if s[i] == "0" else "0") + s[i + 1:]  # noqa: E731
    wrong = [flip(c, i) for i in range(len(c))] + [format(a + b + 1, "b"), format(a ^ b, "b")]
    return Raw(text, c, [w for w in wrong if w != c], "Add column by column with carries (1 + 1 = 10).", "Number Systems")
