"""Python Programming generators. Answers come from really executing the generated snippet."""
from __future__ import annotations

import contextlib
import io
import random

from ..qtypes import GenerationError, Raw, code_block, num_distractors
from .registry import register

_SAFE = {k: __builtins__[k] if isinstance(__builtins__, dict) else getattr(__builtins__, k) for k in (
    "print", "range", "len", "sum", "min", "max", "sorted", "list", "dict", "set", "tuple", "str", "int", "float",
    "abs", "enumerate", "zip", "reversed", "round", "bool", "map", "filter", "any", "all", "isinstance", "type",
    "__build_class__", "__name__", "object", "super", "Exception", "ValueError", "repr", "format")}
_SAFE["__name__"] = "snippet"


def run(code: str) -> str:
    """Execute generated (trusted, template-built) code and return what it printed, lines joined by ' / '."""
    buf = io.StringIO()
    env = {"__builtins__": dict(_SAFE), "__name__": "snippet"}
    with contextlib.redirect_stdout(buf):
        exec(code, env)  # noqa: S102 - code is built only from our own templates
    return " / ".join(buf.getvalue().strip().splitlines())


def _try(code: str):
    try:
        return run(code)
    except Exception:
        return None


def _result(rng, topic, intro, code, alts, explain, numeric=False) -> Raw:
    correct = run(code)
    wrong = [w for w in (_try(a) for a in alts) if w is not None and w != correct]
    if numeric or correct.lstrip("-").isdigit():
        try:
            wrong += num_distractors(int(correct), rng)
        except ValueError:
            pass
    return Raw(f"{intro}\n\n{code_block(code)}", correct, wrong, explain, topic)


@register("python", "Basics")
def py_arith(rng: random.Random, d: str) -> Raw:
    a, b, c = rng.randint(7, 60), rng.randint(2, 9), rng.randint(2, 9)
    kind = rng.choice(["floordiv", "mod", "mix", "pow", "negfloor"] if d != "Easy" else ["floordiv", "mod", "mix"])
    if kind == "floordiv":
        code, alts = f"print({a} // {b})", [f"print({a} / {b})", f"print({a} % {b})", f"print(round({a} / {b}))"]
        why = f"`//` is floor division: {a} // {b} = {a // b}."
    elif kind == "mod":
        code, alts = f"print({a} % {b})", [f"print({a} // {b})", f"print({b} % {a})", f"print({a} / {b})"]
        why = f"`%` gives the remainder of {a} divided by {b}."
    elif kind == "mix":
        code = f"print({a} + {b} * {c} - {a} // {b})"
        alts = [f"print(({a} + {b}) * {c} - {a} // {b})", f"print({a} + {b} * ({c} - {a} // {b}))", f"print({a} + {b} * {c} - {a} / {b})"]
        why = "Multiplication and floor division run before + and -, left to right."
    elif kind == "pow":
        e = rng.randint(2, 4)
        code, alts = f"print({b} ** {e} % {c + 5})", [f"print({b} ** ({e} % {c + 5}))", f"print({b} * {e} % {c + 5})", f"print({b} ** {e})"]
        why = f"`**` binds tighter than `%`: {b}**{e} = {b ** e}, then {b ** e} % {c + 5}."
    else:
        code, alts = f"print(-{a} // {b})", [f"print({a} // {b})", f"print(-({a} // {b}))", f"print(int(-{a} / {b}))"]
        why = f"Floor division rounds toward negative infinity: -{a} // {b} = {-a // b}."
    return _result(rng, "Basics", "What is the output of this Python code?", code, alts, why, True)


@register("python", "Basics", ("Easy", "Medium"))
def py_float_div(rng, d):
    b = rng.choice([2, 4, 5, 8])
    a = rng.randint(3, 40)
    code = f"print({a} / {b})"
    return _result(rng, "Basics", "What does this print?", code, [f"print({a} // {b})", f"print(int({a} / {b}))", f"print(round({a} / {b}, 1))"],
                   "In Python 3, `/` always returns a float (even for exact results).")


@register("python", "Lists and Tuples")
def py_slice(rng, d):
    n = rng.randint(6, 9)
    L = rng.sample(range(1, 40), n)
    i, j = rng.randint(0, 2), rng.randint(n - 3, n - 1)
    forms = [f"L[{i}:{j}]", f"L[-{rng.randint(2, 4)}:]", f"L[::{rng.choice([2, 3])}]", f"L[::-1][:{rng.randint(2, 4)}]"]
    if d == "Hard":
        forms += [f"L[{j}:{i}:-1]", f"L[{i}:{j}:{rng.choice([2, 3])}]", f"L[-{rng.randint(2,3)}::-2]"]
    expr = rng.choice(forms)
    code = f"L = {L}\nprint({expr})"
    alts = []
    for delta in (1, -1):
        alts.append(code.replace(f"print({expr})", f"print({expr.replace(']', '').replace('[', '[')[:-0 or None]})") if False else None)
    alts = [f"L = {L}\nprint(L[{i + 1}:{j}])", f"L = {L}\nprint(L[{i}:{j + 1}])", f"L = {L}\nprint(L[{i}:{j - 1}])", f"L = {L}\nprint(L[1:])"]
    return _result(rng, "Lists and Tuples", "What is the output?", code, alts, "Slices are `[start:stop:step]` with stop excluded; negative steps walk backwards.")


@register("python", "Lists and Tuples", ("Medium", "Hard"))
def py_alias(rng, d):
    a = [rng.randint(1, 9) for _ in range(3)]
    x = rng.randint(10, 20)
    kind = rng.choice(["alias", "copy", "tuple"])
    if kind == "alias":
        code = f"a = {a}\nb = a\nb.append({x})\nprint(a)"
        alts = [f"a = {a}\nprint(a)", f"a = {a}\nb = a[:]\nb.append({x})\nprint(a)", f"a = {a}\nb = a + [{x}]\nprint(b[::-1])"]
        why = "`b = a` makes both names point to the same list, so appending through b changes a."
    elif kind == "copy":
        code = f"a = {a}\nb = a[:]\nb.append({x})\nprint(a, b)"
        alts = [f"a = {a}\nb = a\nb.append({x})\nprint(a, b)", f"a = {a}\nb = a[:]\nb.append({x})\nprint(b, a)", f"a = {a}\nprint(a, a)"]
        why = "`a[:]` creates a shallow copy, so the original list stays unchanged."
    else:
        code = f"t = (1, 2, {a})\nt[2].append({x})\nprint(t)"
        alts = [f"t = (1, 2, {a})\nprint(t)", f"t = (1, 2, {a})\nprint(t[2])", f"t = (1, 2, {a})\nprint(len(t))"]
        why = "A tuple is immutable, but a list stored inside it can still be mutated."
    return _result(rng, "Lists and Tuples", "What is the output?", code, alts, why)


@register("python", "Strings")
def py_string(rng, d):
    words = ["programming", "datascience", "algorithm", "database", "notebook", "variable", "function", "tutorial", "network", "elephant"]
    s = rng.choice(words)
    ch = rng.choice(sorted(set(s)))
    ops = {
        "Easy": [f's.upper()', 's[::-1]', f's.count("{ch}")', f's.find("{ch}")', 'len(s)', 's[0] + s[-1]'],
        "Medium": [f's.replace("{ch}", "*")', f's.split("{ch}")', 's[1:5]', 's[-3:]', 's.title()', f's[2:8:2]'],
        "Hard": [f'"-".join(s[:4])', f's.split("{ch}")[-1]', f'" ".join(s[i] for i in range(0, len(s), 3))', f's.replace("{ch}", "", 1)', 'sorted(s)[:3]'],
    }[d]
    expr = rng.choice(ops)
    code = f's = "{s}"\nprint({expr})'
    alts = [f's = "{s}"\nprint({e})' for e in rng.sample(ops, min(3, len(ops))) if e != expr]
    alts += [f's = "{s.upper()}"\nprint({expr})', f's = "{s[::-1]}"\nprint({expr})']
    return _result(rng, "Strings", "What does this print?", code, alts, "Evaluate the string operation step by step; indexes start at 0 and slices exclude the stop index.")


@register("python", "Strings", ("Easy", "Medium", "Hard"))
def py_format(rng, d):
    n, x = rng.randint(3, 999), rng.choice([3.14159, 2.71828, 1.41421, 9.87654])
    forms = [(f'f"{{{n}:05d}}"', "zero-pads to width 5"), (f'f"{{{x}:.2f}}"', "rounds to 2 decimals"),
             (f'f"{{{n}:>6}}"', "right-aligns in width 6"), (f'f"{{{n}:<6}}"', "left-aligns in width 6"), (f'f"{{{n}:b}}"', "formats as binary")]
    if d == "Hard":
        forms += [(f'f"{{{n}:#x}}"', "hex with 0x prefix"), (f'"{{:^7}}".format("{n % 100}")', "centres in width 7")]
    expr, why = rng.choice(forms)
    code = f"print(repr({expr}))"
    alts = [f"print(repr({e}))" for e, _ in forms if e != expr]
    return _result(rng, "Strings", "What is printed? (`repr` shows the string with quotes, so spaces are visible.)", code, alts, f"The format spec {why}.")


@register("python", "Dictionaries and Sets")
def py_dict(rng, d):
    keys = rng.sample(["a", "b", "c", "d", "e", "x", "y"], 4)
    vals = [rng.randint(1, 9) for _ in keys]
    base = "d = {" + ", ".join(f'"{k}": {v}' for k, v in zip(keys, vals)) + "}"
    k0, k1 = keys[0], "z"
    ops = {
        "Easy": [f'print(len(d))', f'print(d["{k0}"])', f'print(d.get("{k1}", 0))', 'print(sum(d.values()))'],
        "Medium": [f'd["{k0}"] += 5\nprint(d["{k0}"])', f'd.pop("{k0}")\nprint(len(d))', f'print(list(d.keys())[-1])', f'd["{k1}"] = 1\nprint(len(d))'],
        "Hard": [f'print(max(d, key=d.get))', f'print(sorted(d.items(), key=lambda kv: kv[1])[0])', f'print({{v: k for k, v in d.items()}}.get({vals[0]}))'],
    }[d]
    body = rng.choice(ops)
    code = f"{base}\n{body}"
    alts = [f"{base}\n{o}" for o in ops if o != body]
    return _result(rng, "Dictionaries and Sets", "What is the output?", code, alts, "Dictionaries map unique keys to values; `.get(key, default)` never raises KeyError.")


@register("python", "Dictionaries and Sets")
def py_sets(rng, d):
    a, b = set(rng.sample(range(1, 12), 5)), set(rng.sample(range(1, 12), 5))
    op = rng.choice(["a | b", "a & b", "a - b", "a ^ b"])
    code = f"a = {sorted(a)}\nb = {sorted(b)}\nprint(len(set(a) {op[2]} set(b)))" if False else f"a = set({sorted(a)})\nb = set({sorted(b)})\nprint(len({op}))"
    alts = [f"a = set({sorted(a)})\nb = set({sorted(b)})\nprint(len({o}))" for o in ("a | b", "a & b", "a - b", "a ^ b") if o != op]
    why = {"a | b": "union", "a & b": "intersection", "a - b": "difference", "a ^ b": "symmetric difference"}[op]
    return _result(rng, "Dictionaries and Sets", "How many elements does the result have?", code, alts, f"`{op}` is the set {why}.", True)


@register("python", "Control Flow")
def py_loop(rng, d):
    a, b, m = rng.randint(1, 4), rng.randint(12, 30), rng.randint(2, 5)
    t = rng.choice(["sum", "count", "while", "break", "continue"]) if d != "Easy" else rng.choice(["sum", "count"])
    if t == "sum":
        code = f"total = 0\nfor i in range({a}, {b}):\n    if i % {m} == 0:\n        total += i\nprint(total)"
        alts = [code.replace(f"range({a}, {b})", f"range({a}, {b + 1})"), code.replace(f"range({a}, {b})", f"range({a + 1}, {b})"), code.replace("total += i", "total += 1")]
        why = f"Add every multiple of {m} in [{a}, {b - 1}]; the stop value {b} is excluded."
    elif t == "count":
        code = f"count = 0\nfor i in range({a}, {b}):\n    if i % {m} != 0:\n        count += 1\nprint(count)"
        alts = [code.replace("!= 0", "== 0"), code.replace(f"range({a}, {b})", f"range({a}, {b + 1})"), code.replace(f"range({a}, {b})", f"range({a - 1 if a > 1 else 0}, {b})")]
        why = "Count the numbers in the range that are not divisible by the divisor."
    elif t == "while":
        n = rng.randint(20, 400)
        code = f"n = {n}\nsteps = 0\nwhile n > 1:\n    n //= 2\n    steps += 1\nprint(steps)"
        alts = [code.replace("n //= 2", "n //= 3"), code.replace("n > 1", "n > 0"), code.replace("n //= 2", "n -= 2")]
        why = f"Halving {n} (floor) until it reaches 1 takes floor(log2({n})) steps."
    elif t == "break":
        k = rng.randint(3, 8)
        code = f"s = 0\nfor i in range(1, 12):\n    if i == {k}:\n        break\n    s += i\nprint(s)"
        alts = [code.replace("break", "continue"), code.replace("range(1, 12)", "range(0, 12)").replace("s += i", "s += i + 1"), code.replace(f"i == {k}", f"i == {k + 1}")]
        why = f"The loop stops when i reaches {k}, so only 1..{k - 1} are added."
    else:
        k = rng.randint(3, 8)
        code = f"s = 0\nfor i in range(1, 11):\n    if i % {k} == 0:\n        continue\n    s += i\nprint(s)"
        alts = [code.replace("continue", "break"), code.replace("range(1, 11)", "range(1, 10)"), code.replace("== 0", "!= 0")]
        why = f"`continue` skips multiples of {k}; all other numbers from 1 to 10 are added."
    return _result(rng, "Control Flow", "What is printed?", code, alts, why, True)


@register("python", "Comprehensions")
def py_comp(rng, d):
    a, b, m, r, k = rng.randint(1, 5), rng.randint(10, 20), rng.randint(2, 4), 0, rng.randint(2, 5)
    forms = {
        "Easy": [f"print([x * {k} for x in range({a}, {a + 5})])", f"print(sum(x for x in range({a}, {b})))"],
        "Medium": [f"print([x for x in range({a}, {b}) if x % {m} == {r}])", f"print(len([x for x in range({a}, {b}) if x % {m} != 0]))", f"print(sum(x * x for x in range({a}, {a + 5})))"],
        "Hard": [f"print({{x: x * x for x in range({a}, {a + 4})}})", f"print(len({{x % {m + 1} for x in range({a}, {b})}}))", f"print([x * y for x in range(1, 4) for y in range(x, 4)])"],
    }[d]
    code = rng.choice(forms)
    alts = [f for f in forms if f != code]
    alts += [code.replace("range(", "range(1 + ", 1) if False else code.replace(f"{a}, ", f"{a + 1}, ", 1)]
    return _result(rng, "Comprehensions", "What is the output?", code, alts, "Evaluate the comprehension: loop → optional filter → expression.")


@register("python", "Functions")
def py_func(rng, d):
    n = rng.randint(3, 7)
    kind = rng.choice(["fact", "fib", "default", "args", "mutdefault", "scope"]) if d != "Easy" else rng.choice(["fact", "default", "args"])
    if kind == "fact":
        code = f"def f(n):\n    return 1 if n <= 1 else n * f(n - 1)\nprint(f({n}))"
        alts = [code.replace("n * f", "n + f"), code.replace("n <= 1", "n <= 2"), f"def f(n):\n    return 1 if n <= 1 else n * f(n - 1)\nprint(f({n + 1}))"]
        why = f"Recursive factorial: f({n}) = {n}!."
    elif kind == "fib":
        code = f"def fib(n):\n    return n if n < 2 else fib(n - 1) + fib(n - 2)\nprint(fib({n + 3}))"
        alts = [code.replace(f"fib({n + 3})", f"fib({n + 2})"), code.replace(f"fib({n + 3})", f"fib({n + 4})"), code.replace("fib(n - 2)", "fib(n - 3)")]
        why = "Fibonacci with fib(0)=0, fib(1)=1."
    elif kind == "default":
        x, y = rng.randint(2, 6), rng.randint(2, 6)
        code = f"def f(x, y={y}):\n    return x * y\nprint(f({x}), f({x}, {x}))"
        alts = [f"def f(x, y={y}):\n    return x + y\nprint(f({x}), f({x}, {x}))", f"def f(x, y={y}):\n    return x * y\nprint(f({y}), f({x}, {y}))", f"def f(x, y={y}):\n    return x * y\nprint(f({x}, {y}), f({x}))"]
        why = "The default is used only when the argument is omitted."
    elif kind == "args":
        nums = ", ".join(str(rng.randint(1, 9)) for _ in range(rng.randint(3, 5)))
        code = f"def f(*a, k=2):\n    return sum(a) * k\nprint(f({nums}))"
        alts = [code.replace("* k", "+ k"), code.replace("sum(a)", "len(a)"), code.replace("k=2", "k=3")]
        why = "`*a` collects positional arguments into a tuple; k keeps its default of 2."
    elif kind == "mutdefault":
        code = f"def add(x, lst=[]):\n    lst.append(x)\n    return lst\nprint(add({n}))\nprint(add({n + 1}))"
        alts = [f"def add(x, lst=None):\n    lst = lst or []\n    lst.append(x)\n    return lst\nprint(add({n}))\nprint(add({n + 1}))",
                f"def add(x, lst=[]):\n    lst.append(x)\n    return lst\nprint(add({n}))\nprint(add({n + 1}))\nprint(len(add(0)))"]
        why = "The default list is created once and shared by every call, so values accumulate."
        correct = run(code)
        wrong = [f"[{n}] / [{n + 1}]", f"[{n + 1}] / [{n}, {n + 1}]", f"[{n}, {n + 1}] / [{n}, {n + 1}]"]
        return Raw(f"What is the output?\n\n{code_block(code)}", correct, wrong, why, "Functions")
    else:
        code = f"x = {n}\ndef f():\n    x = x + 1\n    return x\ntry:\n    print(f())\nexcept Exception:\n    print('error')"
        alts = [code.replace("x = x + 1", "global x\n    x = x + 1")]
        correct = run(code)
        wrong = [str(n + 1), str(n), "None"]
        return Raw(f"What is the output?\n\n{code_block(code)}", correct, wrong, "Assigning to x inside f makes x local, so reading it first raises UnboundLocalError (caught → 'error').", "Functions")
    return _result(rng, "Functions", "What is the output?", code, alts, why, True)


@register("python", "OOP", ("Medium", "Hard"))
def py_oop(rng, d):
    n = rng.randint(2, 5)
    kind = rng.choice(["classvar", "override", "super"])
    if kind == "classvar":
        code = f"class C:\n    count = 0\n    def __init__(self):\n        C.count += 1\nobjs = [C() for _ in range({n})]\nprint(C.count)"
        alts = [code.replace("C.count += 1", "self.count = 1"), code.replace("C.count += 1", "self.count += 2"), code.replace(f"range({n})", f"range({n + 1})")]
        why = "`count` is a class attribute shared by all instances; each constructor call increments it."
    elif kind == "override":
        k = rng.randint(2, 9)
        code = f"class A:\n    def v(self):\n        return {k}\nclass B(A):\n    def v(self):\n        return {k} * 2\nprint(A().v(), B().v())"
        alts = [code.replace(f"{k} * 2", f"{k} + 2"), f"class A:\n    def v(self):\n        return {k}\nclass B(A):\n    pass\nprint(A().v(), B().v())"]
        why = "B overrides v(), so B().v() uses the subclass version."
    else:
        k = rng.randint(2, 9)
        code = f"class A:\n    def v(self):\n        return {k}\nclass B(A):\n    def v(self):\n        return super().v() + 1\nprint(B().v())"
        alts = [code.replace("super().v() + 1", "1"), code.replace("+ 1", "* 2"), code.replace("super().v()", "self.v()") if False else code.replace("+ 1", "+ 2")]
        why = "`super().v()` calls the parent method, then the subclass adds 1."
    return _result(rng, "OOP", "What is the output?", code, alts, why, True)
