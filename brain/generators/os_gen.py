"""Operating Systems generators: scheduling, page replacement, disk scheduling, memory, deadlock."""
from __future__ import annotations

import random
from fractions import Fraction

from ..qtypes import Raw, fmt, md_table
from .registry import register


def _avg(x: Fraction) -> str:
    return f"{float(x):.2f}"


def _fcfs(procs):                       # procs: list of (name, arrival, burst)
    t, res = 0, {}
    for n, a, b in sorted(procs, key=lambda p: (p[1], p[0])):
        t = max(t, a); res[n] = (t - a, t + b - a); t += b
    return res                          # name -> (waiting, turnaround)


def _sjf(procs):
    t, res, left = 0, {}, list(procs)
    while left:
        ready = [p for p in left if p[1] <= t] or [min(left, key=lambda p: p[1])]
        n, a, b = min(ready, key=lambda p: (p[2], p[1], p[0]))
        t = max(t, a); res[n] = (t - a, t + b - a); t += b; left.remove((n, a, b))
    return res


def _rr(procs, q):                      # all arrive at 0
    rem = {n: b for n, _, b in procs}; order = [n for n, _, _ in procs]; t, done = 0, {}
    queue = list(order)
    while queue:
        n = queue.pop(0); run = min(q, rem[n]); t += run; rem[n] -= run
        if rem[n]: queue.append(n)
        else: done[n] = t
    burst = {n: b for n, _, b in procs}
    return {n: (done[n] - burst[n], done[n]) for n in done}


@register("os", "CPU Scheduling")
def cpu_scheduling(rng: random.Random, d: str) -> Raw:
    n = {"Easy": 3, "Medium": 4, "Hard": 4}[d]
    names = [f"P{i + 1}" for i in range(n)]
    bursts = [rng.randint(2, 9) for _ in range(n)]
    arr = [0] * n if d != "Hard" else sorted(rng.randint(0, 4) for _ in range(n))
    procs = list(zip(names, arr, bursts))
    algo = rng.choice(["FCFS", "SJF"]) if d != "Medium" else rng.choice(["FCFS", "SJF", "RR"])
    if d == "Hard":
        algo = rng.choice(["FCFS", "SJF"])
    q = rng.choice([2, 3])
    res = {"FCFS": _fcfs(procs), "SJF": _sjf(procs)}
    if all(a == 0 for _, a, _ in procs):
        res["RR"] = _rr(procs, q)
    metric = rng.choice(["waiting", "turnaround"])
    idx = 0 if metric == "waiting" else 1
    avg = lambda r: Fraction(sum(v[idx] for v in r.values()), len(r))  # noqa: E731
    c = _avg(avg(res[algo]))
    wrong = [_avg(avg(r)) for k, r in res.items() if k != algo] + [_avg(avg(res[algo]) + 1), _avg(Fraction(sum(v[1 - idx] for v in res[algo].values()), n))]
    rows = [[nm, a, b] for nm, a, b in procs]
    extra = f" with time quantum {q}" if algo == "RR" else (" (non-preemptive)" if algo == "SJF" else "")
    return Raw(f"{md_table(['Process', 'Arrival', 'Burst'], rows)}\n\nUsing **{algo}**{extra}, what is the average {metric} time?", c, wrong,
               "Waiting = start − arrival; turnaround = completion − arrival. Average over all processes.", "CPU Scheduling")


def _faults(refs, frames, algo):
    mem, faults = [], 0
    for i, p in enumerate(refs):
        if p in mem:
            if algo == "LRU":
                mem.remove(p); mem.append(p)
            continue
        faults += 1
        if len(mem) == frames:
            if algo == "FIFO":
                mem.pop(0)
            elif algo == "LRU":
                mem.pop(0)
            else:                       # OPT: evict the page used farthest in the future
                future = refs[i + 1:]
                far = max(mem, key=lambda x: future.index(x) if x in future else 10 ** 6)
                mem.remove(far)
        mem.append(p)
    return faults


@register("os", "Page Replacement")
def page_replacement(rng, d):
    n = {"Easy": 9, "Medium": 11, "Hard": 13}[d]
    refs = [rng.randint(0, 5) for _ in range(n)]
    frames = rng.choice([3, 4]) if d != "Easy" else 3
    algo = rng.choice(["FIFO", "LRU", "OPT"]) if d != "Easy" else rng.choice(["FIFO", "LRU"])
    vals = {a: _faults(refs, frames, a) for a in ("FIFO", "LRU", "OPT")}
    c = vals[algo]
    wrong = [v for k, v in vals.items() if k != algo] + [c + 1, c - 1 if c > 1 else c + 2, len(set(refs))]
    return Raw(f"Reference string: {' '.join(map(str, refs))}. With {frames} empty frames and **{algo}** page replacement, how many page faults occur?", str(c), [str(w) for w in wrong],
               {"FIFO": "FIFO evicts the oldest loaded page.", "LRU": "LRU evicts the least recently used page.", "OPT": "OPT evicts the page whose next use is farthest in the future."}[algo], "Page Replacement")


@register("os", "Disk Scheduling")
def disk_scheduling(rng, d):
    head = rng.randrange(40, 100, 5)
    lows = rng.sample(range(5, head - 4), 2); highs = rng.sample(range(head + 5, 195), 3)
    reqs = lows + highs; rng.shuffle(reqs)
    algo = rng.choice(["FCFS", "SSTF", "SCAN"]) if d != "Easy" else rng.choice(["FCFS", "SSTF"])

    def fcfs():
        pos, tot = head, 0
        for r in reqs:
            tot += abs(r - pos); pos = r
        return tot

    def sstf():
        pos, tot, left = head, 0, list(reqs)
        while left:
            r = min(left, key=lambda x: (abs(x - pos), x)); tot += abs(r - pos); pos = r; left.remove(r)
        return tot

    def scan():                          # moves up to the last cylinder (199), then reverses
        return (199 - head) + (199 - min(reqs))

    vals = {"FCFS": fcfs(), "SSTF": sstf(), "SCAN": scan()}
    c = vals[algo]
    wrong = [v for k, v in vals.items() if k != algo] + [c + 10, c - 10 if c > 20 else c + 20, max(reqs) - min(reqs)]
    extra = " The head first moves towards higher cylinders and goes all the way to cylinder 199 before reversing." if algo == "SCAN" else ""
    return Raw(f"A disk has cylinders 0–199. The head is at {head}. Pending requests: {', '.join(map(str, reqs))}. What is the total head movement under **{algo}** scheduling?{extra}",
               str(c), [str(w) for w in wrong], "Add up the absolute distances the head travels between consecutive stops.", "Disk Scheduling")


@register("os", "Deadlocks")
def deadlock_formulas(rng, d):
    kind = rng.choice(["min_res", "max_proc", "cpu_util"])
    if kind == "min_res":
        n, m = rng.randint(3, 8), rng.randint(2, 5); c = n * (m - 1) + 1
        text, wrong, why = f"{n} processes each need at most {m} units of the same resource type. What is the minimum number of units that guarantees no deadlock?", [n * m, n * (m - 1), c + 1, n + m], "Worst case every process holds m−1 units: n(m−1) + 1 units guarantee one can finish."
    elif kind == "max_proc":
        r, m = rng.randint(8, 20), rng.randint(2, 4); c = (r - 1) // (m - 1)
        text, wrong, why = f"A system has {r} units of a resource and each process needs at most {m} units. What is the maximum number of processes that can run without any possibility of deadlock?", [r // m, r // (m - 1), c + 1, c - 1], "Need n(m−1) + 1 ≤ R, so n ≤ (R−1)/(m−1)."
    else:
        p, n = rng.choice([Fraction(1, 2), Fraction(3, 5), Fraction(4, 5), Fraction(2, 5)]), rng.randint(2, 4)
        c = f"{float((1 - p ** n) * 100):.1f}%"
        text, why = f"Each process spends a fraction {fmt(p)} of its time waiting for I/O. With {n} processes in memory, what is the CPU utilisation (1 − pⁿ)?", "CPU is idle only when all n processes wait at once: pⁿ."
        wrong = [f"{float(p ** n * 100):.1f}%", f"{float((1 - p) * 100):.1f}%", f"{float((1 - p ** (n - 1)) * 100):.1f}%", f"{float(n * (1 - p) * 100):.1f}%"]
        return Raw(text, c, wrong, why, "Deadlocks")
    return Raw(text, str(c), [str(w) for w in wrong], why, "Deadlocks")


@register("os", "Memory Management")
def memory_management(rng, d):
    kind = rng.choice(["pages", "translate", "alloc", "emat"])
    if kind == "pages":
        v, p = rng.randint(14, 20), rng.randint(9, 12)
        c = 2 ** (v - p)
        text, wrong, why = f"A system has a {v}-bit virtual address and pages of 2^{p} bytes. How many entries does a single-level page table need?", [2 ** v, 2 ** p, 2 ** (v - p + 1), 2 ** (v - p - 1)], "Page-number bits = v − p, so 2^(v−p) entries."
    elif kind == "translate":
        size = rng.choice([512, 1024, 2048]); frames = {pg: rng.randint(2, 9) for pg in range(4)}
        pg, off = rng.randint(0, 3), rng.randint(5, size - 5); la = pg * size + off
        c = frames[pg] * size + off
        table = md_table(["Page", "Frame"], [[k, v] for k, v in frames.items()])
        text = f"Page size is {size} bytes.\n\n{table}\n\nWhat is the physical address for logical address {la}?"
        wrong, why = [pg * size + off, frames[pg] * size, frames[(pg + 1) % 4] * size + off, frames[pg] + off], f"Page = {la} // {size} = {pg}, offset = {off}; physical = frame × size + offset."
    elif kind == "alloc":
        parts = rng.sample([100, 150, 200, 300, 400, 500, 600], 5)
        sizes = [rng.randint(40, 250) for _ in range(3)]
        strat = rng.choice(["first-fit", "best-fit", "worst-fit"])
        free = list(parts); placed = []
        for s in sizes:
            fit = [x for x in free if x >= s]
            if not fit:
                placed.append(None); continue
            pick = fit[0] if strat == "first-fit" else min(fit) if strat == "best-fit" else max(fit)
            placed.append(pick); free[free.index(pick)] = pick - s
        if None in placed:
            raise_ = __import__("brain.qtypes", fromlist=["GenerationError"]).GenerationError
            raise raise_("process did not fit")
        c = placed[-1]
        text = f"Free partitions (in KB, in memory order): {parts}. Processes of sizes {sizes} KB arrive in order and are placed using **{strat}** (a partition's leftover stays available). What was the size of the partition originally used for the last process?"
        wrong, why = [p for p in parts if p != c][:4], "Place each process in turn: first-fit takes the first big-enough hole, best-fit the smallest, worst-fit the largest."
    else:
        ma, pf = rng.choice([100, 200]), rng.choice([8, 10, 20]) * 10 ** 6
        inv = rng.choice([1000, 10000, 100000]); p = Fraction(1, inv)
        emat = (1 - p) * ma + p * pf
        c = f"{float(emat):.1f} ns"
        text = f"Memory access time is {ma} ns, a page fault takes {pf:,} ns, and the page-fault rate is 1 in {inv:,}. What is the effective access time?"
        wrong, why = [f"{float(ma + p * pf):.1f} ns", f"{ma} ns", f"{float(p * pf):.1f} ns", f"{float(emat * 2):.1f} ns"], "EAT = (1 − p)·memory time + p·fault time."
        return Raw(text, c, wrong, why, "Memory Management")
    return Raw(text, str(c), [str(w) for w in wrong], why, "Memory Management")
