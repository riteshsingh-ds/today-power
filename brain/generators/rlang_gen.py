"""Data Science using R (CD-301) generators. R behaviour is emulated carefully (1-based, column-major, recycling)."""
from __future__ import annotations

import random
from fractions import Fraction

from ..qtypes import Raw, code_block, fmt, num_distractors
from .registry import register


def rprint(vals) -> str:
    """Format like R's print() for a short atomic vector."""
    def one(v):
        if isinstance(v, bool):
            return "TRUE" if v else "FALSE"
        if isinstance(v, str):
            return f'"{v}"'
        if isinstance(v, (Fraction, float)):
            return fmt(float(v))
        return str(v)
    if not isinstance(vals, (list, tuple)):
        vals = [vals]
    return "[1] " + " ".join(one(v) for v in vals) if vals else "integer(0)"


def _res(topic, intro, code, correct, wrong, why):
    return Raw(f"{intro}\n\n{code_block(code, 'r')}", correct, wrong, why, topic)


@register("rlang", "Vectors")
def r_vector_ops(rng: random.Random, d: str) -> Raw:
    n = rng.randint(5, 6)
    x = [rng.randint(1, 20) for _ in range(n)]
    t = sorted(x)[n // 2]
    k = rng.randint(2, n - 1)
    ops = {
        "Easy": [("sum(x)", sum(x)), ("length(x)", n), ("max(x)", max(x)), ("min(x)", min(x)), (f"x[{k}]", x[k - 1]), ("x[1] + x[length(x)]", x[0] + x[-1])],
        "Medium": [("x[-1]", x[1:]), ("rev(x)", x[::-1]), (f"x[x > {t}]", [v for v in x if v > t]), (f"which(x == {x[k - 1]})", [i + 1 for i, v in enumerate(x) if v == x[k - 1]]),
                   (f"cumsum(x)[{k}]", sum(x[:k])), ("x * 2", [v * 2 for v in x]), ("sort(x)", sorted(x))],
        "Hard": [(f"x[c(1, {k})]", [x[0], x[k - 1]]), ("diff(x)", [x[i + 1] - x[i] for i in range(n - 1)]), (f"sum(x > {t})", sum(v > t for v in x)),
                 ("order(x)", sorted(range(1, n + 1), key=lambda i: x[i - 1])), (f"x[-c(1, {n})]", x[1:-1]), ("which.max(x)", x.index(max(x)) + 1), ("range(x)", [min(x), max(x)])],
    }[d]
    expr, val = rng.choice(ops)
    code = f"x <- c({', '.join(map(str, x))})\nprint({expr})"
    wrong = [rprint(v) for e, v in ops if e != expr]
    wrong += [rprint(val + 1) if not isinstance(val, list) else rprint([v + 1 for v in val][:len(val)])]
    return _res("Vectors", "What is the output of this R code?", code, rprint(val), wrong, "R vectors are 1-indexed; a negative index drops that element.")


@register("rlang", "Vectors", ("Medium", "Hard"))
def r_recycling(rng, d):
    a = [rng.randint(1, 9) for _ in range(4)]
    b = [rng.choice([10, 20, 100]) for _ in range(2)]
    kind = rng.choice(["recycle", "compare", "logical_sum"])
    if kind == "recycle":
        val = [a[i] + b[i % 2] for i in range(4)]
        code = f"a <- c({', '.join(map(str, a))})\nb <- c({', '.join(map(str, b))})\nprint(a + b)"
        wrong = [rprint([a[i] + b[0] for i in range(4)]), rprint([a[i] + b[i % 2] for i in range(2)]), rprint([a[i] * b[i % 2] for i in range(4)]), rprint([a[i] + b[1] for i in range(4)])]
        why = "The shorter vector is recycled: b is reused as 10, 20, 10, 20."
    elif kind == "compare":
        t = rng.randint(3, 7)
        val = [v > t for v in a]
        code = f"a <- c({', '.join(map(str, a))})\nprint(a > {t})"
        wrong = [rprint([v >= t for v in a]), rprint([v < t for v in a]), rprint([not v for v in val]), rprint([v > t + 1 for v in a])]
        why = "Comparison is element-wise and returns a logical vector."
    else:
        t = rng.randint(3, 7)
        val = sum(v > t for v in a)
        code = f"a <- c({', '.join(map(str, a))})\nprint(sum(a > {t}))"
        wrong = [rprint(sum(v >= t for v in a)), rprint(sum(a)), rprint(len(a)), rprint(sum(v < t for v in a))]
        why = "TRUE counts as 1 when summed, so sum(condition) counts matches."
    return _res("Vectors", "What does this R code print?", code, rprint(val), wrong, why)


@register("rlang", "Sequences")
def r_seq(rng, d):
    a, k = rng.randint(1, 6), rng.randint(2, 4)
    b = a + k * rng.randint(3, 5)
    kind = rng.choice(["seq_by", "length", "rep_times", "rep_each", "colon"])
    if kind == "seq_by":
        val = list(range(a, b + 1, k)); code = f"print(seq({a}, {b}, by = {k}))"
        wrong = [rprint(list(range(a, b, k))), rprint(list(range(a + 1, b + 1, k))), rprint(list(range(a, b + k + 1, k))), rprint(list(range(a, b + 1)))[:40]]
        why = "seq(from, to, by) includes both endpoints when they are reachable."
    elif kind == "length":
        val = len(range(a, b + 1, k)); code = f"print(length(seq({a}, {b}, by = {k})))"
        wrong = [rprint(val + 1), rprint(val - 1), rprint(b - a), rprint(b - a + 1)]
        why = "Count the terms a, a+k, … up to b."
    elif kind == "rep_times":
        v = [a, b]; val = v * k; code = f"print(rep(c({a}, {b}), times = {k}))"
        wrong = [rprint([a] * k + [b] * k), rprint(v * (k + 1)), rprint(v * (k - 1)), rprint([a, b, k])]
        why = "times repeats the whole vector."
    elif kind == "rep_each":
        v = [a, b]; val = [x for x in v for _ in range(k)]; code = f"print(rep(c({a}, {b}), each = {k}))"
        wrong = [rprint(v * k), rprint([x for x in v for _ in range(k + 1)]), rprint([x for x in v for _ in range(k - 1)]), rprint([a, b] + [k])]
        why = "each repeats every element before moving to the next."
    else:
        val = sum(range(a, b + 1)); code = f"print(sum({a}:{b}))"
        wrong = [rprint(sum(range(a, b))), rprint(sum(range(a + 1, b + 1))), rprint(b - a), rprint(sum(range(a, b + 1)) + b)]
        why = f"{a}:{b} creates every integer from {a} to {b}."
    return _res("Sequences", "What is the output?", code, rprint(val), wrong, why)


@register("rlang", "Matrices")
def r_matrix(rng, d):
    nr, nc = rng.choice([(2, 3), (3, 2), (2, 2), (3, 3)])
    byrow = d != "Easy" and rng.random() < 0.5
    nums = list(range(1, nr * nc + 1))
    grid = [[0] * nc for _ in range(nr)]
    it = iter(nums)
    if byrow:
        for i in range(nr):
            for j in range(nc):
                grid[i][j] = next(it)
    else:
        for j in range(nc):
            for i in range(nr):
                grid[i][j] = next(it)
    i, j = rng.randint(1, nr), rng.randint(1, nc)
    kind = rng.choice(["elem", "rowsum", "dim", "colsum"]) if d != "Easy" else rng.choice(["elem", "dim"])
    extra = ", byrow = TRUE" if byrow else ""
    base = f"m <- matrix(1:{nr * nc}, nrow = {nr}{extra})\n"
    if kind == "elem":
        code, val = base + f"print(m[{i}, {j}])", grid[i - 1][j - 1]
        other = [[g for g in zip(*grid)][j - 1][i - 1] if False else (j - 1) * nr + i, (i - 1) * nc + j]
        wrong = [rprint(grid[(i % nr)][(j - 1)]), rprint(grid[i - 1][j % nc]), rprint(other[0]), rprint(other[1])]
        why = "R fills matrices column by column unless byrow = TRUE."
    elif kind == "rowsum":
        code, val = base + f"print(sum(m[{i}, ]))", sum(grid[i - 1])
        wrong = [rprint(sum(grid[r][j - 1] for r in range(nr))), rprint(sum(sum(r) for r in grid)), rprint(sum(grid[i % nr])), rprint(val + nc)]
        why = "m[i, ] selects row i."
    elif kind == "colsum":
        code, val = base + f"print(sum(m[, {j}]))", sum(grid[r][j - 1] for r in range(nr))
        wrong = [rprint(sum(grid[i - 1])), rprint(sum(sum(r) for r in grid)), rprint(sum(grid[r][j % nc] for r in range(nr))), rprint(val + nr)]
        why = "m[, j] selects column j."
    else:
        code, val = base + "print(dim(m))", [nr, nc]
        wrong = [rprint([nc, nr]), rprint(nr * nc), rprint([nr, nr]), rprint([nr + 1, nc])]
        why = "dim() returns rows then columns."
    return _res("Matrices", "What is the output?", code, rprint(val), wrong, why)


@register("rlang", "Data Frames")
def r_dataframe(rng, d):
    names = rng.sample(["Asha", "Bilal", "Chitra", "Dev", "Esha", "Farhan"], 5)
    scores = [rng.choice([45, 50, 60, 65, 70, 75, 80, 90]) for _ in range(5)]
    t = sorted(scores)[2]
    df = "df <- data.frame(name = c(" + ", ".join(f'"{n}"' for n in names) + "), score = c(" + ", ".join(map(str, scores)) + "))\n"
    kind = rng.choice(["nrow_filter", "max", "mean_ok", "who", "ncol"]) if d != "Easy" else rng.choice(["max", "ncol", "nrow_filter"])
    if kind == "nrow_filter":
        code, val = df + f"print(nrow(df[df$score > {t}, ]))", sum(s > t for s in scores)
        wrong = [rprint(sum(s >= t for s in scores)), rprint(5), rprint(sum(s < t for s in scores)), rprint(val + 1)]
        why = "Logical indexing keeps the rows where the condition is TRUE."
    elif kind == "max":
        code, val = df + "print(max(df$score))", max(scores)
        wrong = [rprint(min(scores)), rprint(sum(scores)), rprint(5), rprint(max(scores) - 5)]
        why = "df$score extracts the column as a vector."
    elif kind == "mean_ok":
        s = sum(scores)
        code, val = df + "print(mean(df$score))", Fraction(s, 5)
        wrong = [rprint(Fraction(s, 4)), rprint(sorted(scores)[2]), rprint(Fraction(s + 5, 5)), rprint(s)]
        why = "mean = sum / count."
    elif kind == "who":
        i = scores.index(max(scores))
        if scores.count(max(scores)) > 1:
            scores[scores.index(max(scores))] += 1
            df = "df <- data.frame(name = c(" + ", ".join(f'"{n}"' for n in names) + "), score = c(" + ", ".join(map(str, scores)) + "))\n"
            i = scores.index(max(scores))
        code, val = df + "print(df$name[which.max(df$score)])", names[i]
        wrong = [rprint(n) for n in names if n != names[i]]
        return _res("Data Frames", "What is the output?", code, rprint(val), wrong, "which.max() returns the position of the largest value; use it to index the name column.")
    else:
        code, val = df + "print(ncol(df))", 2
        wrong = [rprint(5), rprint(3), rprint(1), rprint(10)]
        why = "ncol() counts columns; nrow() counts rows."
    return _res("Data Frames", "What is the output?", code, rprint(val), wrong, why)


@register("rlang", "Apply Family")
def r_apply(rng, d):
    n = rng.randint(3, 6); k = rng.randint(2, 4)
    forms = {
        "Easy": [(f"sapply(1:{n}, function(i) i * {k})", [i * k for i in range(1, n + 1)]), (f"sum(sapply(1:{n}, function(i) i))", sum(range(1, n + 1)))],
        "Medium": [(f"sapply(1:{n}, function(i) i ^ 2)", [i * i for i in range(1, n + 1)]), (f"sum(sapply(1:{n}, function(i) i * {k}))", sum(i * k for i in range(1, n + 1))),
                   (f"sapply(c({n}, {n + 1}, {n + 2}), function(v) v %% {k})", [v % k for v in (n, n + 1, n + 2)])],
        "Hard": [(f"Reduce(`+`, 1:{n})", sum(range(1, n + 1))), (f"Reduce(`*`, 1:{min(n, 5)})", __import__("math").factorial(min(n, 5))),
                 (f"sum(sapply(1:{n}, function(i) if (i %% 2 == 0) i else 0))", sum(i for i in range(1, n + 1) if i % 2 == 0))],
    }[d]
    expr, val = rng.choice(forms)
    wrong = [rprint(v) for e, v in forms if e != expr]
    if isinstance(val, list):
        wrong += [rprint([x + 1 for x in val]), rprint(val[::-1]), rprint(val[:-1])]
    else:
        wrong += [rprint(val + 1), rprint(val - 1), rprint(val * 2)]
    return _res("Apply Family", "What does this R code print?", f"print({expr})", rprint(val), wrong, "sapply applies a function to each element and simplifies the result to a vector; Reduce folds a vector with an operator.")


@register("rlang", "Control Flow")
def r_control(rng, d):
    a, m = rng.randint(8, 20), rng.randint(2, 5)
    kind = rng.choice(["sum_mult", "while", "ifelse"]) if d != "Easy" else "sum_mult"
    if kind == "sum_mult":
        code = f"total <- 0\nfor (i in 1:{a}) {{\n  if (i %% {m} == 0) total <- total + i\n}}\nprint(total)"
        val = sum(i for i in range(1, a + 1) if i % m == 0)
        wrong = [sum(i for i in range(1, a) if i % m == 0), sum(i for i in range(0, a + 1) if i % m == 1), sum(1 for i in range(1, a + 1) if i % m == 0), val + m]
        why = f"Add the multiples of {m} from 1 to {a}."
    elif kind == "while":
        n = rng.randint(5, 9)
        code = f"n <- {n}\ns <- 0\nwhile (n > 0) {{\n  s <- s + n\n  n <- n - 2\n}}\nprint(s)"
        val = sum(range(n, 0, -2)); wrong = [sum(range(n, -1, -2)) + 1, sum(range(n - 1, 0, -2)), n, val + n]
        why = "Add n, n−2, n−4, … while n is positive."
    else:
        v = [rng.randint(1, 9) for _ in range(5)]
        code = f"x <- c({', '.join(map(str, v))})\nprint(sum(ifelse(x > 4, 1, 0)))"
        val = sum(1 for e in v if e > 4); wrong = [sum(1 for e in v if e >= 4), sum(v), 5, sum(1 for e in v if e < 4)]
        why = "ifelse() works element-wise; the 1s are then summed."
    return _res("Control Flow", "What is printed?", code, rprint(val), [rprint(w) for w in wrong if w != val], why)


@register("rlang", "Factors", ("Medium", "Hard"))
def r_factor(rng, d):
    pool = ["low", "mid", "high"]
    x = [rng.choice(pool) for _ in range(7)]
    t = rng.choice(sorted(set(x)))
    kind = rng.choice(["count", "levels", "nlevels", "unique"])
    code0 = f"x <- c({', '.join(chr(34) + v + chr(34) for v in x)})\n"
    if kind == "count":
        code, val = code0 + f'print(sum(x == "{t}"))', x.count(t)
        wrong = [rprint(len(x)), rprint(x.count(t) + 1), rprint(len(set(x))), rprint(max(0, x.count(t) - 1))]
        why = "x == value gives TRUE/FALSE per element; sum counts the TRUEs."
    elif kind == "levels":
        code, val = code0 + "print(levels(factor(x)))", sorted(set(x))
        wrong = [rprint(list(dict.fromkeys(x))), rprint(sorted(set(x), reverse=True)), rprint(len(set(x))), rprint(x[:3])]
        why = "factor() levels are sorted alphabetically, not by order of appearance."
    elif kind == "nlevels":
        code, val = code0 + "print(nlevels(factor(x)))", len(set(x))
        wrong = [rprint(len(x)), rprint(len(set(x)) + 1), rprint(len(set(x)) - 1 or 5), rprint(2 * len(set(x)))]
        why = "nlevels() counts distinct categories."
    else:
        code, val = code0 + "print(unique(x))", list(dict.fromkeys(x))
        wrong = [rprint(sorted(set(x))), rprint(x), rprint(len(set(x))), rprint(list(reversed(list(dict.fromkeys(x)))))]
        why = "unique() keeps the first occurrence of each value, in order of appearance."
    return _res("Factors", "What is the output?", code, rprint(val), [w for w in wrong if w != rprint(val)], why)


@register("rlang", "Functions")
def r_strings(rng, d):
    w = rng.choice(["datascience", "regression", "dataframe", "analytics"])
    n = rng.randint(2, 4)
    kind = rng.choice(["paste0", "nchar", "substr", "paste_sep"])
    if kind == "paste0":
        code, val = f'print(paste0("id", 1:{n}))', [f"id{i}" for i in range(1, n + 1)]
        wrong = [rprint([f"id {i}" for i in range(1, n + 1)]), rprint([f"id{i}" for i in range(0, n)]), rprint(f"id1:{n}"), rprint([f"{i}id" for i in range(1, n + 1)])]
        why = "paste0 joins with no separator and recycles the shorter argument."
    elif kind == "nchar":
        code, val = f'print(nchar("{w}"))', len(w)
        wrong = [rprint(len(w) - 1), rprint(len(w) + 1), rprint(len(set(w))), rprint(len(w) // 2)]
        why = "nchar() counts characters."
    elif kind == "substr":
        code, val = f'print(toupper(substr("{w}", 1, {n + 1})))', w[: n + 1].upper()
        wrong = [rprint(w[:n].upper()), rprint(w[1: n + 1].upper()), rprint(w[: n + 1]), rprint(w[: n + 2].upper())]
        why = "substr(x, start, stop) is 1-based and inclusive."
    else:
        code, val = 'print(paste("a", "b", "c", sep = "-"))', "a-b-c"
        wrong = [rprint("a b c"), rprint("abc"), rprint("a-b-c-"), rprint("-a-b-c")]
        why = "paste() uses sep between arguments (default is a space)."
    return _res("Functions", "What is the output?", code, rprint(val), wrong, why)
