"""DBMS & SQL generators. SQL answers are computed by running the query on an in-memory SQLite database."""
from __future__ import annotations

import itertools
import random
import sqlite3

from ..qtypes import Raw, md_table, num_distractors
from .registry import register

NAMES = ["Asha", "Bilal", "Chitra", "Dev", "Esha", "Farhan", "Gita", "Hari", "Isha", "Jay", "Kiran", "Lata"]
DEPTS = ["IT", "HR", "Sales", "Ops"]


def _employees(rng, n):
    names = rng.sample(NAMES, n)
    return [(i + 1, names[i], rng.choice(DEPTS), rng.randrange(20, 90, 5) * 1000) for i in range(n)]


def _db(emp, orders=None):
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE Employees(id INTEGER, name TEXT, dept TEXT, salary INTEGER)")
    con.executemany("INSERT INTO Employees VALUES (?,?,?,?)", emp)
    if orders is not None:
        con.execute("CREATE TABLE Orders(oid INTEGER, emp_id INTEGER, amount INTEGER)")
        con.executemany("INSERT INTO Orders VALUES (?,?,?)", orders)
    return con


def _emp_table(emp):
    return md_table(["id", "name", "dept", "salary"], emp)


def _scalar(con, sql):
    row = con.execute(sql).fetchone()
    return row[0]


@register("dbms", "SQL Queries")
def sql_where_count(rng, d):
    n = {"Easy": 6, "Medium": 7, "Hard": 8}[d]
    emp = _employees(rng, n)
    dept, cut = rng.choice(DEPTS), rng.randrange(30, 70, 5) * 1000
    forms = {
        "Easy": [f"SELECT COUNT(*) FROM Employees WHERE dept = '{dept}'", f"SELECT COUNT(*) FROM Employees WHERE salary > {cut}"],
        "Medium": [f"SELECT COUNT(*) FROM Employees WHERE dept = '{dept}' AND salary >= {cut}", f"SELECT COUNT(*) FROM Employees WHERE dept = '{dept}' OR salary > {cut}",
                   f"SELECT COUNT(DISTINCT dept) FROM Employees WHERE salary > {cut}"],
        "Hard": [f"SELECT COUNT(*) FROM Employees WHERE NOT (dept = '{dept}' OR salary > {cut})", f"SELECT SUM(salary) / 1000 FROM Employees WHERE dept = '{dept}'",
                 f"SELECT MAX(salary) - MIN(salary) FROM Employees WHERE dept <> '{dept}'"],
    }[d]
    sql = rng.choice(forms)
    con = _db(emp)
    val = _scalar(con, sql)
    if val is None:
        val = 0
    alt_sql = [f for f in forms if f != sql]
    wrong = [str(_scalar(con, a) or 0) for a in alt_sql]
    from ..qtypes import num_distractors as nd
    wrong += nd(val, rng)
    return Raw(f"Table **Employees**:\n\n{_emp_table(emp)}\n\nWhat does this query return?\n\n```sql\n{sql};\n```", str(val), wrong,
               "Apply the WHERE filter row by row, then the aggregate.", "SQL Queries")


@register("dbms", "Aggregation")
def sql_group(rng, d):
    emp = _employees(rng, {"Easy": 6, "Medium": 8, "Hard": 10}[d])
    agg = rng.choice(["SUM(salary)", "MAX(salary)", "COUNT(*)", "MIN(salary)"] if d != "Easy" else ["COUNT(*)", "MAX(salary)"])
    con = _db(emp)
    depts = sorted({e[2] for e in emp})
    target = rng.choice(depts)
    sql = f"SELECT dept, {agg} FROM Employees GROUP BY dept"
    rows = dict(con.execute(sql).fetchall())
    correct = rows[target]
    others = [str(v) for k, v in rows.items() if k != target]
    other_aggs = [a for a in ("SUM(salary)", "MAX(salary)", "COUNT(*)", "MIN(salary)") if a != agg]
    wrong = others + [str(dict(con.execute(f"SELECT dept, {a} FROM Employees GROUP BY dept").fetchall())[target]) for a in other_aggs]
    return Raw(f"Table **Employees**:\n\n{_emp_table(emp)}\n\n```sql\n{sql};\n```\n\nIn the result, what value appears in the second column for dept = '{target}'?",
               str(correct), wrong, "GROUP BY forms one group per dept and the aggregate is computed inside each group.", "Aggregation")


@register("dbms", "Aggregation", ("Medium", "Hard"))
def sql_having(rng, d):
    emp = _employees(rng, 10)
    k = rng.choice([1, 2])
    sql = f"SELECT dept FROM Employees GROUP BY dept HAVING COUNT(*) > {k}"
    con = _db(emp)
    val = len(con.execute(sql).fetchall())
    wrong = [len(con.execute(f"SELECT dept FROM Employees GROUP BY dept HAVING COUNT(*) >= {k}").fetchall()),
             len(con.execute("SELECT DISTINCT dept FROM Employees").fetchall()),
             len(con.execute(f"SELECT dept FROM Employees WHERE salary > {k * 10000} GROUP BY dept").fetchall())]
    from ..qtypes import num_distractors as nd
    return Raw(f"Table **Employees**:\n\n{_emp_table(emp)}\n\n```sql\n{sql};\n```\n\nHow many rows does this query return?", str(val),
               [str(w) for w in wrong] + nd(val, rng), "HAVING filters groups after aggregation (WHERE filters rows before it).", "Aggregation")


@register("dbms", "SQL Queries")
def sql_order_limit(rng, d):
    emp = _employees(rng, 7)
    while len({e[3] for e in emp}) < 7:
        emp = _employees(rng, 7)
    off = rng.randint(0, 2)
    direction = rng.choice(["DESC", "ASC"])
    sql = f"SELECT name FROM Employees ORDER BY salary {direction} LIMIT 1 OFFSET {off}"
    con = _db(emp)
    val = _scalar(con, sql)
    ranked = [r[0] for r in con.execute(f"SELECT name FROM Employees ORDER BY salary {direction}")]
    wrong = [ranked[i] for i in range(len(ranked)) if ranked[i] != val][:5]
    return Raw(f"Table **Employees**:\n\n{_emp_table(emp)}\n\nWhat does this query return?\n\n```sql\n{sql};\n```", val, wrong,
               "ORDER BY sorts, OFFSET skips rows from the top, LIMIT keeps the next rows.", "SQL Queries")


@register("dbms", "Joins")
def sql_join(rng, d):
    emp = _employees(rng, 5)
    ids = [e[0] for e in emp]
    orders = [(100 + i, rng.choice(ids + [99]), rng.randrange(10, 90, 10)) for i in range(rng.randint(5, 7))]
    con = _db(emp, orders)
    kinds = {"Easy": ["INNER JOIN"], "Medium": ["INNER JOIN", "LEFT JOIN"], "Hard": ["INNER JOIN", "LEFT JOIN", "CROSS JOIN"]}[d]
    kind = rng.choice(kinds)
    on = "" if kind == "CROSS JOIN" else " ON e.id = o.emp_id"
    sql = f"SELECT * FROM Employees e {kind} Orders o{on}"
    val = len(con.execute(sql).fetchall())
    wrong = []
    for k in ("INNER JOIN", "LEFT JOIN", "CROSS JOIN"):
        on2 = "" if k == "CROSS JOIN" else " ON e.id = o.emp_id"
        wrong.append(len(con.execute(f"SELECT * FROM Employees e {k} Orders o{on2}").fetchall()))
    wrong += [len(emp), len(orders)]
    emp_t = md_table(["id", "name", "dept", "salary"], emp)
    ord_t = md_table(["oid", "emp_id", "amount"], orders)
    return Raw(f"**Employees**:\n\n{emp_t}\n\n**Orders**:\n\n{ord_t}\n\nHow many rows does this query return?\n\n```sql\n{sql};\n```", str(val),
               [str(w) for w in wrong] + num_distractors(val, rng), "INNER keeps matching pairs; LEFT also keeps unmatched left rows; CROSS pairs every row with every row.", "Joins")


def _closure(attrs, fds):
    res = set(attrs)
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            if set(l) <= res and not set(r) <= res:
                res |= set(r); changed = True
    return res


def _rand_fds(rng, letters, k):
    fds = []
    while len(fds) < k:
        lhs = "".join(sorted(rng.sample(letters, rng.choice([1, 1, 2]))))
        rhs = rng.choice([c for c in letters if c not in lhs])
        if (lhs, rhs) not in fds:
            fds.append((lhs, rhs))
    return fds


@register("dbms", "Normalization")
def fd_closure(rng, d):
    letters = list("ABCDE")[: 4 if d == "Easy" else 5]
    fds = _rand_fds(rng, letters, {"Easy": 3, "Medium": 4, "Hard": 5}[d])
    start = "".join(sorted(rng.sample(letters, rng.choice([1, 2]))))
    cl = "".join(sorted(_closure(start, fds)))
    wrong = ["".join(sorted(set(start) | {c})) for c in letters if c not in start][:3] + ["".join(sorted(set(letters)))]
    wrong += ["".join(sorted(_closure(start, fds[:-1])))]
    fd_text = ", ".join(f"{l} → {r}" for l, r in fds)
    return Raw(f"Relation R({', '.join(letters)}) has the functional dependencies: {fd_text}. What is the attribute closure ({start})⁺?", cl, wrong,
               "Start with the given attributes and keep adding the right side of any FD whose left side is already included.", "Normalization")


@register("dbms", "Normalization", ("Medium", "Hard"))
def candidate_key(rng, d):
    letters = list("ABCDE")[: 4 if d == "Medium" else 5]
    for _ in range(60):
        fds = _rand_fds(rng, letters, rng.randint(3, 5))
        full = set(letters)
        keys = []
        for r in range(1, len(letters) + 1):
            for comb in itertools.combinations(letters, r):
                if _closure(comb, fds) == full and not any(set(k) <= set(comb) for k in keys):
                    keys.append("".join(comb))
        if len(keys) == 1 and 1 <= len(keys[0]) <= 3:
            break
    else:
        keys = ["".join(letters)]
        fds = []
    key = keys[0]
    supers = ["".join(c) for r in range(1, len(letters) + 1) for c in itertools.combinations(letters, r)
              if _closure(c, fds) == set(letters) and "".join(c) != key]
    nonkeys = ["".join(c) for r in range(1, len(letters)) for c in itertools.combinations(letters, r) if _closure(c, fds) != set(letters)]
    wrong = nonkeys[:2] + supers[:1] + nonkeys[2:5]
    fd_text = ", ".join(f"{l} → {r}" for l, r in fds)
    return Raw(f"Relation R({', '.join(letters)}) has FDs: {fd_text}. Which set of attributes is the (only) candidate key?", key, wrong,
               "A candidate key is a minimal set of attributes whose closure contains every attribute.", "Normalization")


@register("dbms", "Relational Model")
def relational_counts(rng, d):
    m, n = rng.randint(3, 12), rng.randint(3, 12)
    kind = rng.choice(["product", "union_max", "join_max", "superkeys", "select"])
    if kind == "product":
        c, text, why = m * n, f"Relation R has {m} tuples and S has {n} tuples. How many tuples does R × S contain?", "The Cartesian product pairs every tuple of R with every tuple of S."
        wrong = [m + n, m * n - 1, max(m, n), m * n + n]
    elif kind == "union_max":
        c, text, why = m + n, f"R has {m} tuples and S has {n} tuples (union-compatible). What is the maximum number of tuples in R ∪ S?", "The union is largest when R and S share no tuples: |R| + |S|."
        wrong = [max(m, n), m * n, m + n - 1, abs(m - n)]
    elif kind == "join_max":
        c, text, why = m * n, f"R(A, B) has {m} tuples and S(B, C) has {n} tuples. What is the maximum number of tuples in the natural join R ⋈ S?", "If every tuple shares the same B value, every pair joins: |R|·|S|."
        wrong = [m + n, min(m, n), max(m, n), m * n + 1]
    elif kind == "superkeys":
        a = rng.randint(3, 8); c = 2 ** (a - 1)
        text, why = f"A relation has {a} attributes and exactly one candidate key consisting of a single attribute. How many superkeys does it have?", "Any set containing the key attribute is a superkey: 2^(n−1) sets."
        wrong = [2 ** a, 2 ** a - 1, a, 2 ** (a - 1) - 1]
    else:
        c, text, why = m, f"A selection σ(condition) is applied to a relation with {m} tuples. What is the maximum number of tuples in the result?", "Selection can only keep or drop tuples, never add them."
        wrong = [0, m + 1, m * 2, m - 1 if m > 1 else m + 2]
    return Raw(text, str(c), [str(w) for w in wrong], why, "Relational Model")
