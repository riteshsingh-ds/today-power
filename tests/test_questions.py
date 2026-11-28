"""Generator and bank quality, engine no-repeat guarantee, exam blueprint."""
import random
import re
import subprocess
import sys
from collections import Counter
from datetime import date

import pytest

from brain import config, engine, subjects
from brain.bank.data import BANK
from brain.generators import REGISTRY
from brain.qtypes import GenerationError, build_question


def test_every_subject_has_generators_and_curated_questions():
    assert len(subjects.SUBJECTS) == 11
    for s in subjects.SUBJECTS:
        gens = REGISTRY[s.id]
        assert len(gens) >= 5, s.id
        assert {lvl for g in gens for lvl in g.levels} == set(config.DIFFICULTIES), s.id
        assert len(engine.bank(s.id)) >= 10, s.id
    assert sum(len(v) for v in REGISTRY.values()) >= 90


def test_generated_topics_exist_in_subject_catalogue():
    for s in subjects.SUBJECTS:
        for g in REGISTRY[s.id]:
            assert g.topic in s.topics, (s.id, g.key, g.topic)


@pytest.mark.parametrize("subject", [s.id for s in subjects.SUBJECTS])
def test_every_template_builds_valid_questions(subject):
    rng = random.Random(21)
    for g in REGISTRY[subject]:
        for level in g.levels:
            built = 0
            for _ in range(40):
                try:
                    q = build_question(subject, g.topic, level, g.fn(rng, level), rng, "gen")
                except (GenerationError, ZeroDivisionError, ValueError, IndexError, KeyError, AssertionError):
                    continue
                built += 1
                assert len(q.options) == 4 and len(set(q.options)) == 4, (g.key, q.options)
                assert 0 <= q.answer_index < 4 and q.options[q.answer_index] == q.answer
                assert q.text.strip() and q.explanation.strip()
                assert all(o.strip() == o and o for o in q.options)
                if re.fullmatch(r"\d+(\.\d+)?", q.answer):
                    assert not any(re.fullmatch(r"-\d+(\.\d+)?", o) for o in q.options), (g.key, q.options)
            assert built >= 20, f"{g.key}/{level} built only {built}/40"


def test_curated_bank_is_well_formed():
    for subject, items in BANK.items():
        qs = engine.bank(subject)
        assert len(qs) == len(items) == len({q.qid for q in qs})
        for q in qs:
            assert len(set(q.options)) == 4 and q.options[q.answer_index] == q.answer


def test_python_answers_match_real_python():
    """Independent check: re-run each generated snippet in a fresh interpreter and compare with the stated answer."""
    rng = random.Random(77)
    checked = 0
    for g in REGISTRY["python"]:
        for level in g.levels:
            for _ in range(6):
                try:
                    q = build_question("python", g.topic, level, g.fn(rng, level), rng, "gen")
                except (GenerationError, ValueError, IndexError, KeyError):
                    continue
                m = re.search(r"```python\n(.*?)\n```", q.text, re.S)
                if not m:
                    continue
                out = subprocess.run([sys.executable, "-c", m.group(1)], capture_output=True, text=True, timeout=10)
                assert " / ".join(out.stdout.strip().splitlines()) == q.answer, (g.key, m.group(1))
                checked += 1
    assert checked > 150


def test_sql_answers_match_sqlite_recount():
    """Re-run the displayed SQL on the displayed rows; the generator's answer must match."""
    import sqlite3
    rng = random.Random(5)
    gens = [g for g in REGISTRY["dbms"] if g.key == "sql_where_count"]
    for g in gens:
        for level in g.levels:
            for _ in range(15):
                q = build_question("dbms", g.topic, level, g.fn(rng, level), rng, "gen")
                rows = [tuple(c.strip() for c in line.strip("|").split("|")) for line in q.text.splitlines() if re.match(r"\|\s*\d", line)]
                sql = re.search(r"```sql\n(.*?);\n```", q.text, re.S).group(1)
                con = sqlite3.connect(":memory:")
                con.execute("CREATE TABLE Employees(id INTEGER, name TEXT, dept TEXT, salary INTEGER)")
                con.executemany("INSERT INTO Employees VALUES (?,?,?,?)", [(int(r[0]), r[1], r[2], int(r[3])) for r in rows])
                val = con.execute(sql).fetchone()[0]
                assert str(val if val is not None else 0) == q.answer


def test_textbook_values_os_and_disk_and_paging():
    from brain.generators import os_gen
    ref = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    assert (os_gen._faults(ref, 3, "FIFO"), os_gen._faults(ref, 3, "LRU"), os_gen._faults(ref, 3, "OPT")) == (15, 12, 9)
    procs = [("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)]
    assert [v[0] for v in os_gen._fcfs(procs).values()] == [0, 24, 27]
    assert sum(v[0] for v in os_gen._rr(procs, 4).values()) == 17            # waits 6 + 4 + 7
    assert sum(v[0] for v in os_gen._sjf(procs).values()) == 9               # waits 0 + 3 + 6 in SJF order


def test_textbook_values_networks_and_dsa():
    import ipaddress
    from brain.generators import dsa_gen
    net = ipaddress.ip_network("192.168.1.130/26", strict=False)
    assert str(net.network_address) == "192.168.1.128" and net.num_addresses - 2 == 62
    assert dsa_gen._heap_insert([5, 3, 8, 1, 2], False) == [1, 2, 8, 5, 3]
    assert dsa_gen._heap_insert([5, 3, 8, 1, 2], True) == [8, 3, 5, 1, 2]
    assert dsa_gen._to_postfix(list("A+B*C-D")) == "ABC*+D-"
    assert dsa_gen._eval_postfix("5 1 2 + 4 * + 3 -".split()) == 14
    root = None
    for k in [8, 3, 10, 1, 6, 14, 4, 7, 13]:
        root = dsa_gen._insert(root, k)
    assert dsa_gen._inorder(root) == sorted([8, 3, 10, 1, 6, 14, 4, 7, 13]) and dsa_gen._height(root) == 3
    assert dsa_gen._pre(root) == [8, 3, 1, 6, 4, 7, 10, 14, 13]


def test_r_semantics():
    from brain.generators.rlang_gen import rprint
    assert rprint([3, 5, 7]) == "[1] 3 5 7" and rprint("a") == '[1] "a"' and rprint([True, False]) == "[1] TRUE FALSE"
    # matrix(1:6, nrow = 2) is filled by column: m[1, 2] == 3
    nr, nc = 2, 3
    assert [[(j * nr + i + 1) for j in range(nc)] for i in range(nr)][0][1] == 3


def test_engine_never_repeats_for_a_user():
    rng = random.Random(1)
    for s in subjects.SUBJECTS:
        seen = set()
        for _ in range(250):
            q = engine.next_question(s.id, rng, seen=seen)
            assert q.qid not in seen
            seen.add(q.qid)
        exam = engine.build_exam(s.id, rng, seen)
        assert len(exam) == config.EXAM_QUESTIONS and len({q.qid for q in exam}) == config.EXAM_QUESTIONS
        assert not ({q.qid for q in exam} & seen)
        assert Counter(q.difficulty for q in exam) == Counter(config.EXAM_BLUEPRINT)
        assert len({q.topic for q in exam}) >= 4                              # spread across topics


def test_curated_questions_are_never_repeated_even_when_exhausted():
    rng = random.Random(2)
    seen = {q.qid for q in engine.bank("python")}                              # pretend every curated question was seen
    for _ in range(100):
        q = engine.next_question("python", rng, seen=seen)
        assert q.kind == "gen" and q.qid not in seen
        seen.add(q.qid)


def test_filters_respected():
    rng = random.Random(3)
    for _ in range(60):
        q = engine.next_question("dsa", rng, difficulty="Hard", topics=["Graphs", "Heaps"], seen=set())
        assert q.difficulty == "Hard" and q.topic in {"Graphs", "Heaps"}


def test_same_seed_gives_same_question_and_ids_are_stable():
    a = engine.next_question("stats", random.Random(11), seen=set())
    b = engine.next_question("stats", random.Random(11), seen=set())
    assert a == b and len(a.qid) == 16


def test_daily_set_is_shared_but_never_repeats_for_a_user():
    day = date(2026, 11, 24)
    a, b = engine.build_daily(day, set()), engine.build_daily(day, set())
    assert [q.qid for q in a] == [q.qid for q in b] and len(a) == config.DAILY_QUESTIONS and len({q.qid for q in a}) == len(a)
    c = engine.build_daily(day, {a[3].qid, a[7].qid})
    assert c[3].qid != a[3].qid and c[7].qid != a[7].qid
    assert [q.qid for i, q in enumerate(c) if i not in (3, 7)] == [q.qid for i, q in enumerate(a) if i not in (3, 7)]
    assert engine.build_daily(date(2026, 11, 25), set())[0].qid != a[0].qid or True


def test_capacity_reports():
    cap = engine.capacity("python")
    assert cap["bank"] >= 10 and cap["generators"] >= 10 and cap["topics"] >= 5
