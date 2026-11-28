"""Machine Learning Fundamentals generators."""
from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qtypes import Raw, fmt, md_table
from .registry import register


@register("ml", "Evaluation Metrics")
def confusion_metrics(rng: random.Random, d: str) -> Raw:
    tp, fp, fn, tn = rng.randint(10, 60), rng.randint(2, 30), rng.randint(2, 30), rng.randint(10, 80)
    m = {
        "Accuracy": Fraction(tp + tn, tp + fp + fn + tn), "Precision": Fraction(tp, tp + fp), "Recall": Fraction(tp, tp + fn),
        "Specificity": Fraction(tn, tn + fp), "F1 score": Fraction(2 * tp, 2 * tp + fp + fn),
    }
    pool = ["Accuracy", "Precision", "Recall"] if d == "Easy" else list(m)
    name = rng.choice(pool)
    table = md_table(["", "Predicted Positive", "Predicted Negative"], [["Actual Positive", tp, fn], ["Actual Negative", fp, tn]])
    c = f"{float(m[name]):.2f}"
    wrong = [f"{float(v):.2f}" for k, v in m.items() if k != name]
    return Raw(f"{table}\n\nFrom this confusion matrix, compute the **{name}** (rounded to 2 decimals).", c, wrong,
               {"Accuracy": "(TP+TN) / total", "Precision": "TP / (TP+FP)", "Recall": "TP / (TP+FN)", "Specificity": "TN / (TN+FP)", "F1 score": "2TP / (2TP+FP+FN)"}[name], "Evaluation Metrics")


@register("ml", "Regression")
def linreg_predict(rng, d):
    m, c0 = rng.randint(1, 5), rng.randint(-3, 6)
    xs = rng.sample(range(1, 9), 3)
    pts = ", ".join(f"({x}, {m * x + c0})" for x in sorted(xs))
    x_new = rng.randint(9, 15)
    c = m * x_new + c0
    wrong = [m * x_new, (m + 1) * x_new + c0, m * x_new - c0, m * (x_new + 1) + c0, c0 * x_new + m]
    return Raw(f"A linear model y = w·x + b is fitted exactly to the points {pts}. What does it predict for x = {x_new}?", str(c), [str(w) for w in wrong],
               f"The points lie on y = {m}x {'+' if c0 >= 0 else '−'} {abs(c0)}; substitute x = {x_new}.", "Regression")


@register("ml", "Regression")
def error_metrics(rng, d):
    n = 4
    yt = [rng.randint(2, 12) for _ in range(n)]
    yp = [v + rng.choice([-3, -2, -1, 1, 2, 3]) for v in yt]
    err = [a - b for a, b in zip(yt, yp)]
    mse, mae = Fraction(sum(e * e for e in err), n), Fraction(sum(abs(e) for e in err), n)
    rmse = math.sqrt(float(mse))
    name = rng.choice(["MSE", "MAE", "RMSE"]) if d != "Easy" else rng.choice(["MSE", "MAE"])
    vals = {"MSE": f"{float(mse):.2f}", "MAE": f"{float(mae):.2f}", "RMSE": f"{rmse:.2f}"}
    wrong = [v for k, v in vals.items() if k != name] + [f"{float(sum(err) / n):.2f}", f"{float(mse) + 1:.2f}"]
    return Raw(f"Actual values: {yt}. Predicted values: {yp}. Compute the {name} (2 decimals).", vals[name], wrong,
               {"MSE": "mean of squared errors", "MAE": "mean of absolute errors", "RMSE": "square root of the MSE"}[name], "Regression")


@register("ml", "Classification")
def knn_vote(rng, d):
    for _ in range(100):
        pts = [(rng.randint(0, 8), rng.randint(0, 8), rng.choice("AB")) for _ in range(5)]
        q = (rng.randint(0, 8), rng.randint(0, 8))
        dist = sorted(((x - q[0]) ** 2 + (y - q[1]) ** 2, lab, (x, y)) for x, y, lab in pts)
        ds = [t[0] for t in dist]
        if len(set(ds)) == 5 and len({p[:2] for p in pts}) == 5:
            break
    k = 3
    votes = [lab for _, lab, _ in dist[:k]]
    win = max("AB", key=votes.count)
    c = f"Class {win} ({votes.count(win)} of {k} votes)"
    opts = {f"Class {l} ({v} of {k} votes)" for l in "AB" for v in (1, 2, 3)} - {c}
    rows = [[f"P{i + 1}", f"({x}, {y})", lab] for i, (x, y, lab) in enumerate(pts)]
    return Raw(f"Training data:\n\n{md_table(['Point', '(x, y)', 'Class'], rows)}\n\nUsing k = 3 nearest neighbours with Euclidean distance, classify the query point ({q[0]}, {q[1]}). What is the prediction?",
               c, sorted(opts), "Find the 3 closest training points and take a majority vote.", "Classification")


@register("ml", "Optimization")
def gradient_step(rng, d):
    a, w0 = rng.randint(1, 8), rng.randint(-6, 12)
    lr = rng.choice([Fraction(1, 10), Fraction(1, 4), Fraction(1, 2)])
    if w0 == a:
        w0 += 3
    grad = 2 * (w0 - a)
    w1 = w0 - lr * grad
    c = fmt(float(w1))
    wrong = [fmt(float(w0 + lr * grad)), fmt(float(w0 - grad)), fmt(float(w0 - lr * (w0 - a))), fmt(float(w0 - lr))]
    return Raw(f"Gradient descent minimises L(w) = (w − {a})². Starting at w = {w0} with learning rate {fmt(lr)}, what is w after ONE update?", c, wrong,
               f"dL/dw = 2(w − {a}) = {grad}; w_new = w − lr·gradient.", "Optimization")


@register("ml", "Decision Trees")
def impurity(rng, d):
    a, b = rng.choice([(1, 1), (1, 3), (3, 1), (2, 6), (4, 4), (5, 3), (3, 7), (1, 2), (2, 1), (9, 1)])
    n = a + b
    p, q = a / n, b / n
    if rng.random() < 0.5:
        g = 1 - p * p - q * q
        c, kind = f"{g:.3f}", "Gini impurity"
        wrong = [f"{p:.3f}", f"{1 - g:.3f}", f"{-(p * math.log2(p) + q * math.log2(q)):.3f}", f"{g / 2:.3f}"]
        why = "Gini = 1 − Σ pᵢ²."
    else:
        e = -(p * math.log2(p) + q * math.log2(q))
        c, kind = f"{e:.3f}", "entropy (base 2)"
        wrong = [f"{1 - p * p - q * q:.3f}", f"{p:.3f}", f"{-(p * math.log(p) + q * math.log(q)):.3f}", f"{e / 2:.3f}"]
        why = "Entropy = −Σ pᵢ log₂ pᵢ."
    return Raw(f"A tree node contains {a} positive and {b} negative examples. What is its {kind} (3 decimals)?", c, wrong, why, "Decision Trees")


@register("ml", "Model Selection")
def model_selection(rng, d):
    kind = rng.choice(["split", "kfold", "grid", "folds_size"])
    if kind == "split":
        n, pct = rng.choice([200, 500, 1000, 250]), rng.choice([70, 80, 75])
        c, text = n * (100 - pct) // 100, f"A dataset has {n} rows and is split {pct}% train / {100 - pct}% test. How many rows are in the test set?"
        wrong = [n * pct // 100, n // 2, n - 100, c + 10]
        why = f"{100 - pct}% of {n}."
    elif kind == "kfold":
        n, k = rng.choice([(100, 5), (120, 6), (200, 10), (150, 5)])
        c, text = n * (k - 1) // k, f"In {k}-fold cross-validation on {n} rows, how many rows are used for TRAINING in each round?"
        wrong = [n // k, n, n * (k - 1) // k - 10, n // 2]
        why = f"Each fold of {n // k} rows is held out once; the other {k - 1} folds train."
    elif kind == "grid":
        h, k = rng.randint(2, 5), rng.choice([3, 5])
        c, text = h * k, f"Grid search tries {h} hyper-parameter settings with {k}-fold cross-validation. How many models are trained in total (excluding a final refit)?"
        wrong = [h + k, h * k + 1, h * k - k, h ** k]
        why = "Every setting is evaluated on every fold: settings × folds."
    else:
        n, k = rng.choice([(60, 3), (80, 4), (100, 5), (90, 6)])
        c, text = n // k, f"A dataset of {n} samples is divided into {k} equal folds. How many samples are in each fold?"
        wrong = [n * k, n - k, n // (k + 1), n // k + 5]
        why = "Divide the data evenly by the number of folds."
    return Raw(text, str(c), [str(w) for w in wrong], why, "Model Selection")


@register("ml", "Classification")
def distance_metrics(rng, d):
    a, b, c_ = rng.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15)])
    x1, y1 = rng.randint(0, 5), rng.randint(0, 5)
    x2, y2 = x1 + a, y1 + b
    kind = rng.choice(["euclid", "manhattan"])
    if kind == "euclid":
        c, text = c_, f"What is the Euclidean distance between ({x1}, {y1}) and ({x2}, {y2})?"
        wrong, why = [a + b, c_ + 1, c_ * c_, abs(a - b)], "√((Δx)² + (Δy)²)."
    else:
        c, text = a + b, f"What is the Manhattan distance between ({x1}, {y1}) and ({x2}, {y2})?"
        wrong, why = [c_, a * b, abs(a - b), a + b + 1], "|Δx| + |Δy|."
    return Raw(text, str(c), [str(w) for w in wrong], why, "Classification")


@register("ml", "Optimization", ("Easy", "Medium"))
def activations(rng, d):
    xs = [rng.randint(-6, 6) for _ in range(5)]
    c = sum(max(0, v) for v in xs)
    wrong = [sum(xs), sum(abs(v) for v in xs), sum(min(0, v) for v in xs), c + 1]
    return Raw(f"A neuron layer applies ReLU to the inputs {xs}. What is the sum of the outputs?", str(c), [str(w) for w in wrong], "ReLU(x) = max(0, x); negative inputs become 0.", "Optimization")
