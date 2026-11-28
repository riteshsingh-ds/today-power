"""Subject catalogue: 11 subjects chosen for a BTech CSE (Data Science) programme."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Subject:
    id: str
    name: str
    code: str                 # short monogram printed on the certificate emblem
    color: str                # accent colour (hex)
    blurb: str
    topics: tuple[str, ...]
    skills: tuple[str, ...]   # printed on the certificate


SUBJECTS: tuple[Subject, ...] = (
    Subject("python", "Python Programming", "PY", "#4f8ef7",
            "Syntax, data types, control flow, functions and comprehensions.",
            ("Basics", "Strings", "Lists and Tuples", "Dictionaries and Sets", "Control Flow", "Functions", "Comprehensions", "OOP"),
            ("Python syntax", "Data structures", "Functions", "Comprehensions")),
    Subject("dsa", "Data Structures & Algorithms", "DSA", "#22c55e",
            "Stacks, queues, trees, heaps, hashing, graphs, sorting and complexity.",
            ("Stack", "Queue", "Trees", "Heaps", "Hashing", "Graphs", "Sorting", "Searching", "Complexity", "Recursion"),
            ("Stacks and queues", "Trees and heaps", "Graph traversal", "Complexity analysis")),
    Subject("dbms", "DBMS & SQL", "SQL", "#a78bfa",
            "SQL queries, joins, aggregation, normalization and relational concepts.",
            ("SQL Queries", "Joins", "Aggregation", "Normalization", "Relational Model", "Transactions"),
            ("SQL querying", "Joins", "Normalization", "Relational algebra")),
    Subject("stats", "Statistics & Probability", "STA", "#f59e0b",
            "Descriptive statistics, probability, Bayes, distributions and regression.",
            ("Descriptive Statistics", "Probability", "Combinatorics", "Bayes Theorem", "Distributions", "Regression"),
            ("Descriptive statistics", "Probability", "Bayes theorem", "Distributions")),
    Subject("rlang", "Data Science using R (CD-301)", "R", "#38bdf8",
            "R vectors, matrices, data frames, apply family, factors and core functions.",
            ("Vectors", "Sequences", "Matrices", "Data Frames", "Control Flow", "Apply Family", "Factors", "Functions"),
            ("R vectors", "Data frames", "Apply family", "Data wrangling")),
    Subject("ml", "Machine Learning Fundamentals", "ML", "#f43f5e",
            "Metrics, regression, k-NN, decision trees, gradient descent and evaluation.",
            ("Evaluation Metrics", "Regression", "Classification", "Decision Trees", "Optimization", "Model Selection"),
            ("Model evaluation", "Regression", "k-NN", "Gradient descent")),
    Subject("maths", "Engineering Mathematics", "MAT", "#ec4899",
            "Linear algebra, calculus and discrete mathematics for data science.",
            ("Linear Algebra", "Calculus", "Discrete Mathematics", "Series"),
            ("Linear algebra", "Calculus", "Discrete mathematics", "Series and sequences")),
    Subject("os", "Operating Systems", "OS", "#fb923c",
            "CPU scheduling, paging, page replacement, disk scheduling and deadlocks.",
            ("CPU Scheduling", "Page Replacement", "Disk Scheduling", "Memory Management", "Deadlocks"),
            ("CPU scheduling", "Memory management", "Page replacement", "Deadlocks")),
    Subject("cn", "Computer Networks", "NET", "#818cf8",
            "IP addressing, subnetting, delays, flow control and error detection.",
            ("IP Addressing", "Subnetting", "Delays", "Flow Control", "Error Detection"),
            ("IP addressing", "Subnetting", "Delay analysis", "Flow control")),
    Subject("apt", "Aptitude & Logical Reasoning", "APT", "#a3e635",
            "Placement aptitude: percentages, work, interest, series and reasoning.",
            ("Percentages", "Profit and Loss", "Interest", "Time and Work", "Speed and Distance", "Number Series", "Reasoning"),
            ("Quantitative aptitude", "Number series", "Logical reasoning", "Problem solving")),
    Subject("digital", "Digital Logic & Computer Organization", "COA", "#2dd4bf",
            "Number systems, Boolean logic, memory, cache and pipelining.",
            ("Number Systems", "Boolean Logic", "Memory", "Cache", "Pipelining"),
            ("Number systems", "Boolean logic", "Memory organization", "Pipelining")),
)

BY_ID = {s.id: s for s in SUBJECTS}


def get(subject_id: str) -> Subject:
    return BY_ID[subject_id]
