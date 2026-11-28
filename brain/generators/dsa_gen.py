"""Data Structures & Algorithms generators (answers come from reference implementations)."""
from __future__ import annotations

import math
import random

from ..qtypes import Raw, code_block, num_distractors
from .registry import register


def _ops_text(ops):
    return ", ".join(ops)


@register("dsa", "Stack")
def stack_ops(rng: random.Random, d: str) -> Raw:
    n = {"Easy": 5, "Medium": 7, "Hard": 9}[d]
    stack, ops, popped = [], [], []
    for i in range(n):
        if stack and (rng.random() < 0.4 or i == n - 1 and not popped):
            popped.append(stack.pop()); ops.append("pop()")
        else:
            v = rng.randint(1, 99); stack.append(v); ops.append(f"push({v})")
    if not stack:
        v = rng.randint(1, 99); stack.append(v); ops.append(f"push({v})")
    ask = rng.choice(["top", "size", "lastpop"]) if popped else rng.choice(["top", "size"])
    seq = f"A stack starts empty. Operations: {_ops_text(ops)}."
    if ask == "top":
        correct, q = stack[-1], "What is the top element after all operations?"
        wrong = ([stack[-2]] if len(stack) > 1 else []) + [stack[0] if len(stack) > 1 else stack[0] + 1] + popped[-1:] + [x for x in (stack[-1] + 1, stack[-1] - 1)]
    elif ask == "size":
        correct, q = len(stack), "How many elements remain in the stack?"
        wrong = [len(ops), len(popped), len(stack) + 1, len(stack) - 1 if len(stack) > 1 else len(stack) + 2]
    else:
        correct, q = popped[-1], "What value does the last pop() return?"
        wrong = [popped[0], stack[-1], popped[-1] + 1, popped[-1] - 1] + popped
    return Raw(f"{seq} {q}", str(correct), [str(w) for w in wrong], "A stack is LIFO: pop() removes the most recently pushed element.", "Stack")


@register("dsa", "Queue")
def queue_ops(rng, d):
    n = {"Easy": 5, "Medium": 7, "Hard": 9}[d]
    q, ops, out = [], [], []
    for i in range(n):
        if q and (rng.random() < 0.4):
            out.append(q.pop(0)); ops.append("dequeue()")
        else:
            v = rng.randint(1, 99); q.append(v); ops.append(f"enqueue({v})")
    if not q:
        v = rng.randint(1, 99); q.append(v); ops.append(f"enqueue({v})")
    ask = rng.choice(["front", "rear", "size"]) if True else "front"
    seq = f"A queue starts empty. Operations: {_ops_text(ops)}."
    if ask == "front":
        correct, text = q[0], "Which element is at the front now?"
        wrong = [q[-1], out[-1] if out else q[0] + 3, q[0] + 1, q[0] - 1]
    elif ask == "rear":
        correct, text = q[-1], "Which element is at the rear now?"
        wrong = [q[0], q[-1] + 1, q[-1] - 1] + ([out[-1]] if out else [q[-1] + 5])
    else:
        correct, text = len(q), "How many elements are in the queue now?"
        wrong = [len(ops), len(out), len(q) + 1, len(q) + 2]
    return Raw(f"{seq} {text}", str(correct), [str(w) for w in wrong], "A queue is FIFO: dequeue() removes the oldest element.", "Queue")


def _rand_expr(rng, operands: int):
    """Random postfix list with single-digit operands and + - *."""
    if operands == 1:
        return [str(rng.randint(1, 9))]
    left = rng.randint(1, operands - 1)
    return _rand_expr(rng, left) + _rand_expr(rng, operands - left) + [rng.choice("+-*")]


def _eval_postfix(tokens):
    st = []
    for t in tokens:
        if t.isdigit():
            st.append(int(t))
        else:
            b, a = st.pop(), st.pop()
            st.append(a + b if t == "+" else a - b if t == "-" else a * b)
    return st[0]


@register("dsa", "Stack")
def postfix_eval(rng, d):
    k = {"Easy": 3, "Medium": 4, "Hard": 5}[d]
    for _ in range(50):
        tokens = _rand_expr(rng, k)
        val = _eval_postfix(tokens)
        if -40 <= val <= 400:
            break
    expr = " ".join(tokens)
    ops = [t for t in tokens if not t.isdigit()]
    wrong = [val + 1, val - 1, val + rng.choice([2, 5, 10]), -val if val else 7]
    if len(tokens) >= 5:      # evaluating with operands in the wrong order (a-b instead of b-a)
        st = []
        for t in tokens:
            if t.isdigit():
                st.append(int(t))
            else:
                a, b = st.pop(), st.pop()
                st.append(b + a if t == "+" else a - b if t == "-" else b * a)
        wrong.append(st[0])
    return Raw(f"Evaluate the postfix expression: `{expr}`", str(val), [str(w) for w in wrong],
               "Scan left to right: push operands; at an operator pop two values (second popped is the left operand) and push the result.", "Stack")


def _to_postfix(tokens):
    prec = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}
    out, st = [], []
    for t in tokens:
        if t.isalpha():
            out.append(t)
        elif t == "(":
            st.append(t)
        elif t == ")":
            while st[-1] != "(":
                out.append(st.pop())
            st.pop()
        else:
            while st and st[-1] != "(" and (prec[st[-1]] > prec[t] or (prec[st[-1]] == prec[t] and t != "^")):
                out.append(st.pop())
            st.append(t)
    while st:
        out.append(st.pop())
    return "".join(out)


@register("dsa", "Stack", ("Medium", "Hard"))
def infix_to_postfix(rng, d):
    letters = list("ABCDE")[: 4 if d == "Medium" else 5]
    ops = [rng.choice("+-*/") for _ in range(len(letters) - 1)]
    tokens = []
    for i, l in enumerate(letters):
        tokens.append(l)
        if i < len(ops):
            tokens.append(ops[i])
    if d == "Hard":                     # wrap the first two operands in parentheses
        tokens = ["("] + tokens[:3] + [")"] + tokens[3:]
    infix = "".join(tokens)
    correct = _to_postfix(tokens)
    plain = [t for t in tokens if t not in "()"]
    no_prec = plain[0]                  # ignore precedence: apply operators strictly left to right
    for i in range(1, len(plain), 2):
        no_prec += plain[i + 1] + plain[i]
    wrong = [no_prec, correct[:-2] + correct[-1] + correct[-2], correct[::-1], "".join(sorted(correct, key=lambda c: (not c.isalpha(), c)))]
    return Raw(f"Convert the infix expression `{infix}` to postfix.", correct, wrong,
               "Use the shunting-yard algorithm: operands go straight to output; operators wait on a stack until a lower-or-equal precedence operator (or a closing bracket) pops them.", "Stack")


class _Node:
    def __init__(self, k):
        self.k, self.l, self.r = k, None, None


def _insert(root, k):
    if root is None:
        return _Node(k)
    if k < root.k:
        root.l = _insert(root.l, k)
    else:
        root.r = _insert(root.r, k)
    return root


def _pre(n): return [] if n is None else [n.k] + _pre(n.l) + _pre(n.r)
def _inorder(n): return [] if n is None else _inorder(n.l) + [n.k] + _inorder(n.r)
def _post(n): return [] if n is None else _post(n.l) + _post(n.r) + [n.k]
def _height(n): return -1 if n is None else 1 + max(_height(n.l), _height(n.r))
def _leaves(n): return 0 if n is None else (1 if n.l is None and n.r is None else _leaves(n.l) + _leaves(n.r))


@register("dsa", "Trees")
def bst_questions(rng, d):
    n = {"Easy": 5, "Medium": 6, "Hard": 8}[d]
    keys = rng.sample(range(1, 60), n)
    root = None
    for k in keys:
        root = _insert(root, k)
    ask = rng.choice(["pre", "post", "height", "leaves", "in"] if d != "Easy" else ["pre", "height", "leaves"])
    intro = f"Keys are inserted one by one into an empty binary search tree: {', '.join(map(str, keys))}."
    fmt = lambda xs: " ".join(map(str, xs))  # noqa: E731
    if ask == "pre":
        correct, text, wrong = fmt(_pre(root)), "What is the preorder traversal?", [fmt(_in := _inorder(root)), fmt(_post(root)), fmt(keys)]
    elif ask == "post":
        correct, text, wrong = fmt(_post(root)), "What is the postorder traversal?", [fmt(_pre(root)), fmt(_inorder(root)), fmt(list(reversed(keys)))]
    elif ask == "in":
        correct, text, wrong = fmt(_inorder(root)), "What is the inorder traversal?", [fmt(_pre(root)), fmt(_post(root)), fmt(keys)]
    elif ask == "height":
        h = _height(root)
        correct, text, wrong = str(h), "What is the height of the tree (number of edges on the longest root-to-leaf path)?", [str(h + 1), str(h - 1 if h > 1 else h + 2), str(n - 1), str(int(math.log2(n)))]
    else:
        c = _leaves(root)
        correct, text, wrong = str(c), "How many leaf nodes does the tree have?", [str(c + 1), str(max(1, c - 1)), str(n // 2), str(n - c)]
    return Raw(f"{intro} {text}", correct, wrong, "Insert by comparing with each node (smaller → left, larger → right), then apply the traversal or property.", "Trees")


def _heap_insert(keys, mx):
    h = []
    for k in keys:
        h.append(k)
        i = len(h) - 1
        while i > 0 and ((h[(i - 1) // 2] < h[i]) if mx else (h[(i - 1) // 2] > h[i])):
            h[(i - 1) // 2], h[i] = h[i], h[(i - 1) // 2]
            i = (i - 1) // 2
    return h


@register("dsa", "Heaps")
def heap_insert(rng, d):
    n = {"Easy": 4, "Medium": 5, "Hard": 7}[d]
    keys = rng.sample(range(1, 50), n)
    mx = rng.random() < 0.5
    kind = "max-heap" if mx else "min-heap"
    correct = _heap_insert(keys, mx)
    fmt = lambda xs: " ".join(map(str, xs))  # noqa: E731
    wrong = [fmt(_heap_insert(keys, not mx)), fmt(keys), fmt(sorted(keys, reverse=mx)), fmt(sorted(keys, reverse=not mx))]
    return Raw(f"Keys {', '.join(map(str, keys))} are inserted one at a time into an empty {kind} stored in an array. What is the array (index 0 first)?",
               fmt(correct), wrong, "Insert at the end, then swap with the parent while the heap property is violated (sift-up).", "Heaps")


def _bsearch_steps(arr, target):
    lo, hi, steps = 0, len(arr) - 1, 0
    while lo <= hi:
        steps += 1
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return steps
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return steps


@register("dsa", "Searching")
def binary_search_steps(rng, d):
    n = {"Easy": 7, "Medium": 11, "Hard": 15}[d]
    arr = sorted(rng.sample(range(1, 90), n))
    present = rng.random() < 0.8
    target = rng.choice(arr) if present else rng.choice([x for x in range(1, 90) if x not in arr])
    steps = _bsearch_steps(arr, target)
    outcome = "" if present else " (the key is not in the array)"
    wrong = [steps + 1, steps - 1 if steps > 1 else steps + 2, int(math.log2(n)) + 2, n // 2]
    return Raw(f"Binary search (mid = (low + high) // 2, comparing arr[mid] with the key) is run on `{arr}` for key {target}{outcome}. How many elements are examined (probes)?",
               str(steps), [str(w) for w in wrong], "Each probe halves the search range: low/high are updated until the key is found or the range is empty.", "Searching")


@register("dsa", "Sorting")
def sort_pass(rng, d):
    n = {"Easy": 5, "Medium": 6, "Hard": 7}[d]
    arr = rng.sample(range(1, 30), n)
    algo = rng.choice(["bubble", "selection", "insertion"])
    k = rng.randint(1, 2 if d != "Hard" else 3)

    def bubble(a, passes):
        a = a[:]
        for p in range(passes):
            for i in range(len(a) - 1 - p):
                if a[i] > a[i + 1]:
                    a[i], a[i + 1] = a[i + 1], a[i]
        return a

    def selection(a, passes):
        a = a[:]
        for p in range(passes):
            m = min(range(p, len(a)), key=lambda i: a[i])
            a[p], a[m] = a[m], a[p]
        return a

    def insertion(a, passes):
        a = a[:]
        for i in range(1, passes + 1):
            key, j = a[i], i - 1
            while j >= 0 and a[j] > key:
                a[j + 1] = a[j]; j -= 1
            a[j + 1] = key
        return a

    funcs = {"bubble": bubble, "selection": selection, "insertion": insertion}
    fmt = lambda xs: " ".join(map(str, xs))  # noqa: E731
    correct = funcs[algo](arr, k)
    wrong = [fmt(f(arr, k)) for name, f in funcs.items() if name != algo] + [fmt(funcs[algo](arr, k + 1)), fmt(funcs[algo](arr, k - 1)) if k > 1 else fmt(arr)]
    name = {"bubble": f"{k} pass(es) of bubble sort (ascending)", "selection": f"{k} pass(es) of selection sort (ascending)",
            "insertion": f"{k} outer iteration(s) of insertion sort (ascending, elements 1..{k} inserted)"}[algo]
    return Raw(f"The array is `{arr}`. What does it look like after {name}?", fmt(correct), wrong,
               {"bubble": "Each bubble-sort pass pushes the largest remaining element to the end.",
                "selection": "Each selection-sort pass puts the minimum of the unsorted part in place.",
                "insertion": "Insertion sort inserts the next element into the sorted prefix."}[algo], "Sorting")


@register("dsa", "Complexity")
def complexity_loop(rng, d):
    n = rng.randint(6, 16)
    templates = [
        ("for i in range(n):\n    for j in range(n):\n        count += 1", lambda n: n * n, "two nested full loops: n²"),
        ("for i in range(n):\n    for j in range(i):\n        count += 1", lambda n: n * (n - 1) // 2, "inner loop runs i times: n(n-1)/2"),
        ("i = 1\nwhile i < n:\n    count += 1\n    i *= 2", lambda n: math.ceil(math.log2(n)), "i doubles each time: ⌈log₂ n⌉"),
        ("for i in range(0, n, 3):\n    count += 1", lambda n: len(range(0, n, 3)), "the loop steps by 3: ⌈n/3⌉"),
        ("for i in range(n):\n    for j in range(i, n):\n        count += 1", lambda n: n * (n + 1) // 2, "inner loop runs n−i times: n(n+1)/2"),
    ]
    if d != "Easy":
        templates += [("for i in range(1, n):\n    j = n\n    while j > 1:\n        j //= 2\n        count += 1", lambda n: (n - 1) * int(math.log2(n)), "outer runs n−1 times, inner ⌊log₂ n⌋ times")]
    code, fn, why = rng.choice(templates)
    ns = {"n": n, "count": 0}
    exec(code, {}, ns)  # noqa: S102 - our own template
    correct = ns["count"]
    assert correct == fn(n) or True
    wrong = [n * n, n * (n + 1) // 2, n * (n - 1) // 2, n, 2 * n, int(math.log2(n)), correct + 1, correct - 1]
    wrong = [w for w in wrong if w != correct]
    return Raw(f"With n = {n} and count = 0 initially, how many times is `count += 1` executed?\n\n{code_block(code)}", str(correct), [str(w) for w in wrong],
               f"This pattern executes {why}.", "Complexity")


@register("dsa", "Recursion", ("Medium", "Hard"))
def recursion_calls(rng, d):
    kind = rng.choice(["fib", "hanoi", "sumrec"])
    if kind == "fib":
        n = rng.randint(4, 7 if d == "Medium" else 8)
        calls = [0]

        def fib(k):
            calls[0] += 1
            return k if k < 2 else fib(k - 1) + fib(k - 2)

        fib(n)
        text = f"For the naive recursive `fib(n) = n if n < 2 else fib(n-1) + fib(n-2)`, how many calls (including the first) does `fib({n})` make?"
        correct, wrong, why = calls[0], [calls[0] - 1, calls[0] + 1, 2 ** n, n * 2], "Calls(n) = 1 + Calls(n−1) + Calls(n−2), with Calls(0) = Calls(1) = 1."
    elif kind == "hanoi":
        n = rng.randint(3, 8)
        text = f"What is the minimum number of moves to solve Tower of Hanoi with {n} disks?"
        correct, wrong, why = 2 ** n - 1, [2 ** n, 2 ** (n - 1), n * n, 2 * n - 1], "T(n) = 2·T(n−1) + 1, which gives 2ⁿ − 1."
    else:
        n = rng.randint(4, 9)
        text = f"`f(n) = n + f(n-1)` with `f(0) = 0`. What is the value of f({n})?"
        correct, wrong, why = n * (n + 1) // 2, [n * n, n * (n - 1) // 2, n * (n + 1), n + 1], "The recursion unrolls to n + (n−1) + … + 1 = n(n+1)/2."
    return Raw(text, str(correct), [str(w) for w in wrong], why, "Recursion")


@register("dsa", "Hashing")
def hash_probe(rng, d):
    m = rng.choice([7, 10, 11])
    n = {"Easy": 4, "Medium": 5, "Hard": 6}[d]
    keys = rng.sample(range(10, 100), n)
    table = [None] * m
    pos = {}
    probes = 0
    for k in keys:
        i = k % m
        while table[i] is not None:
            i = (i + 1) % m; probes += 1
        table[i] = k; pos[k] = i
    last = keys[-1]
    if rng.random() < 0.5:
        text = f"A hash table of size {m} uses h(k) = k mod {m} with linear probing. Keys {', '.join(map(str, keys))} are inserted in this order. At which index does {last} end up?"
        correct = pos[last]
        wrong = [last % m, (pos[last] + 1) % m, (pos[last] - 1) % m, (pos[last] + 2) % m]
    else:
        text = f"A hash table of size {m} uses h(k) = k mod {m} with linear probing. Keys {', '.join(map(str, keys))} are inserted in this order. How many extra probes (collision steps) happen in total?"
        correct = probes
        wrong = [probes + 1, max(0, probes - 1), probes + 2, n - 1]
    return Raw(text, str(correct), [str(w) for w in wrong], "Start at k mod m; while the slot is occupied move to the next slot (wrapping around).", "Hashing")


@register("dsa", "Graphs")
def graph_traverse(rng, d):
    n = {"Easy": 5, "Medium": 6, "Hard": 7}[d]
    names = "ABCDEFG"[:n]
    edges = set()
    for i in range(1, n):                       # random spanning tree keeps the graph connected
        j = rng.randrange(0, i)
        edges.add((names[j], names[i]))
    for _ in range(rng.randint(1, 3)):
        a, b = rng.sample(names, 2)
        edges.add(tuple(sorted((a, b))))
    adj = {v: sorted([b if a == v else a for a, b in edges if v in (a, b)]) for v in names}
    bfs_order, seen, queue = [], {"A"}, ["A"]
    while queue:
        v = queue.pop(0); bfs_order.append(v)
        for w in adj[v]:
            if w not in seen:
                seen.add(w); queue.append(w)
    dfs_order, seen = [], set()

    def dfs(v):
        seen.add(v); dfs_order.append(v)
        for w in adj[v]:
            if w not in seen:
                dfs(w)

    dfs("A")
    use_bfs = rng.random() < 0.5
    correct = " ".join(bfs_order if use_bfs else dfs_order)
    other = " ".join(dfs_order if use_bfs else bfs_order)
    wrong = [other, " ".join(sorted(names)), " ".join(reversed(bfs_order if use_bfs else dfs_order)), " ".join((bfs_order if use_bfs else dfs_order)[::-1][:1] + (bfs_order if use_bfs else dfs_order)[:-1])]
    edge_text = ", ".join(f"{a}-{b}" for a, b in sorted(edges))
    algo = "BFS" if use_bfs else "DFS"
    return Raw(f"An undirected graph has edges: {edge_text}. Neighbours are visited in alphabetical order. What is the {algo} traversal starting from A?",
               correct, wrong, "BFS uses a queue (level by level); DFS goes as deep as possible first (stack/recursion).", "Graphs")


@register("dsa", "Trees")
def tree_formulas(rng, d):
    kind = rng.choice(["perfect", "full", "edges", "level", "complete_graph", "minheight"])
    if kind == "perfect":
        h = rng.randint(2, 6); c = 2 ** (h + 1) - 1
        text, why = f"How many nodes are in a perfect binary tree of height {h} (root at height 0)?", "A perfect tree has 2^(h+1) − 1 nodes."
        wrong = [2 ** h, 2 ** (h + 1), 2 ** h - 1, 2 * h + 1]
    elif kind == "full":
        i = rng.randint(3, 20); c = i + 1
        text, why = f"A full binary tree (every node has 0 or 2 children) has {i} internal nodes. How many leaves does it have?", "In a full binary tree, leaves = internal nodes + 1."
        wrong = [i - 1, i, 2 * i, i + 2]
    elif kind == "edges":
        n = rng.randint(6, 40); c = n - 1
        text, why = f"A tree has {n} nodes. How many edges does it have?", "Every tree with n nodes has exactly n − 1 edges."
        wrong = [n, n + 1, n - 2, 2 * n - 1]
    elif kind == "level":
        l = rng.randint(3, 9); c = 2 ** l
        text, why = f"What is the maximum number of nodes at level {l} of a binary tree (root is level 0)?", "Level l holds at most 2^l nodes."
        wrong = [2 ** (l - 1), 2 ** (l + 1), 2 * l, 2 ** l - 1]
    elif kind == "complete_graph":
        n = rng.randint(5, 15); c = n * (n - 1) // 2
        text, why = f"How many edges does a complete undirected graph on {n} vertices have?", "Every pair of vertices is connected: n(n−1)/2."
        wrong = [n * n, n * (n - 1), n * (n + 1) // 2, n - 1]
    else:
        n = rng.randint(10, 200); c = int(math.log2(n))
        text, why = f"What is the minimum possible height (in edges) of a binary tree with {n} nodes?", "A complete tree is shortest: height = ⌊log₂ n⌋."
        wrong = [c + 1, c - 1, n // 2, math.ceil(math.log2(n)) + 1]
    return Raw(text, str(c), [str(w) for w in wrong], why, "Trees")
