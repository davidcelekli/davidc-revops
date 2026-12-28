#!/usr/bin/env python3
"""Learn from a company's own past records and predict the open ones. Standard library only.

  predict.py --history past.csv --open open.csv --id deal --outcome outcome --positive won \
             --period quarter --baseline-by stage --weight amount --text-dir notes/ --out pred/
  predict.py --history finished.csv --open open.csv --id project --outcome final_hours \
             --relative-to lead_estimate --period started --out pred/

Past records carry a known outcome (won or lost, churned or renewed, final hours); open records don't yet.
For each open record it writes a prediction, the three things that moved it most, and how sure it is.

How it learns, and how it checks itself:
- Features are only the columns the open file also has, so nothing recorded after the outcome (a close date,
  a loss reason, the date a customer left) can leak in. Free text (a column, or one file per record in
  --text-dir) adds word-presence features. Columns that are nearly all unique (names, ids) are left out.
- A yes/no outcome is fitted with L2-regularised logistic regression; a number with ridge regression, on the
  log of outcome / --relative-to when that is given (so "how far off is the estimate" is what is learned).
- Backtest: the past is ordered by --period and the latest periods are held back one at a time (--folds);
  each is predicted by a model trained only on earlier periods. The regularisation strength and recency
  weighting are picked on these folds, never on the open records.
- Two plain baselines are scored on the same folds: the simple average of the training rows, and, with
  --baseline-by, the average within each group (for example the win rate of each stage). When the model
  does not beat the better baseline on most folds and on average, the predictions ARE that baseline, and the
  report says so plainly. A model that can't beat a simple average is not shipped as one.

Outputs in --out: predictions.csv, predictions.json (with drivers, intervals and the backtest), report.md.
Confidence is an interval: 10th-90th percentile of 20 bootstrap refits for yes/no outcomes, of backtest
errors for numbers, plus a support count of past rows like this one. With --weight on a yes/no outcome, the
report adds quantiles of the weighted total that comes true (independent outcomes assumed, so the real
spread is likely wider).
"""

import argparse
import csv
import datetime as dt
import glob
import json
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its siblings, also under python -I
import revops_columns  # noqa: E402

POSITIVE_WORDS = {"won", "win", "yes", "true", "1", "closed_won", "closed won", "signed", "converted", "renewed",
                  "churned", "left", "lost_customer"}
NEGATIVE_WORDS = {"lost", "no", "false", "0", "closed_lost", "closed lost", "slipped", "active", "open_lost"}
# Names that mean "recorded once the outcome was known". Dropped even when the open file has them.
AFTER_OUTCOME = {"outcome", "result", "status", "closed", "closed_on", "close_reason", "loss_reason",
                 "lost_reason", "won_date", "date_won", "left", "left_on", "churn_date", "churn_reason",
                 "final_amount", "actual", "actual_hours", "hours_at_the_end", "renewed", "won", "lost"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
QUARTER_RE = re.compile(r"^(\d{4})\s*-?\s*[qQ]([1-4])$")
MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")
WORD_RE = re.compile(r"[a-z][a-z'\-]{2,}")
STOP = set("the and for with that this from have has had was were are not but they their them you your our out "
           "she him her his its will would could should about into over just been also than then when what who "
           "which there here very more most some any all can did does done get got per via one two".split())
L2_GRID = (1.0, 3.0, 10.0, 30.0, 100.0)
HALF_LIVES = (None, 4.0)          # in periods; None weights every past period alike
BOOTSTRAPS = 20
MIN_CATEGORY = 5                  # a category value seen fewer times joins "other"
MAX_WORDS = 150
WIN_SHARE = 0.5                   # the model must win more than this share of folds...
MIN_GAIN = 0.02                   # ...and cut the mean loss by at least 2% against the better baseline


class InputError(ValueError):
    pass


# ---------------------------------------------------------------------------------------------- reading

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    return [{revops_columns.norm(k): (v or "").strip() for k, v in r.items() if k is not None} for r in rows]


def read_texts(folder, ids):
    """{id: text} from files named <id>.<ext> anywhere under folder."""
    want, out = set(ids), {}
    for path in sorted(glob.glob(os.path.join(folder, "**", "*"), recursive=True)):
        stem = os.path.splitext(os.path.basename(path))[0]
        if stem in want and os.path.isfile(path):
            with open(path, encoding="utf-8", errors="replace") as fh:
                out[stem] = out.get(stem, "") + " " + fh.read()
    return out


def to_number(v):
    if v is None:
        return None
    s = str(v).strip().replace(",", "").replace("%", "")
    s = re.sub(r"^[^\d\-.]+", "", s)
    try:
        x = float(s)
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def to_date(v):
    s = str(v or "").strip()
    if DATE_RE.match(s):
        try:
            return dt.date.fromisoformat(s[:10])
        except ValueError:
            return None
    return None


def period_key(v):
    """A sortable key for a period value: a quarter, a month, a date or a number."""
    s = str(v or "").strip()
    m = QUARTER_RE.match(s)
    if m:
        return (int(m.group(1)), int(m.group(2)) * 3)
    m = MONTH_RE.match(s)
    if m:
        return (int(m.group(1)), int(m.group(2)))
    d = to_date(s)
    if d:
        return (d.year, d.month)
    x = to_number(s)
    return (x, 0) if x is not None else None


def outcome_values(rows, outcome, positive, relative_to):
    """(kind, [y]) with kind 'binary' or 'number'. y is None where the outcome is unreadable."""
    raw = [r.get(outcome, "") for r in rows]
    if positive:
        pos = {p.strip().lower() for p in positive.split(",")}
        return "binary", [None if v == "" else (1.0 if v.lower() in pos else 0.0) for v in raw]
    nums = [to_number(v) for v in raw]
    if sum(x is not None for x in nums) >= 0.9 * len(rows) and len({x for x in nums if x is not None}) > 2:
        if relative_to:
            out = []
            for r, x in zip(rows, nums):
                ref = to_number(r.get(relative_to))
                out.append(math.log(x / ref) if x and ref and x > 0 and ref > 0 else None)
            return "number", out
        return "number", nums
    vals = {v.lower() for v in raw if v}
    pos = vals & POSITIVE_WORDS
    if len(pos) == 1:
        p = pos.pop()
        return "binary", [None if v == "" else (1.0 if v.lower() == p else 0.0) for v in raw]
    raise InputError(f"outcome '{outcome}': can't tell which value is the positive one (values: "
                     f"{', '.join(sorted(vals)[:12])}); give --positive")


# ---------------------------------------------------------------------------------------------- features

class Features:
    """Turns a record into a sparse {index: value} vector. Fitted on training rows only."""

    def __init__(self, rows, columns, as_of_col=None, texts=None, words=True):
        self.names, self.index = [], {}
        self.numeric, self.categorical, self.dates = [], {}, []
        self.as_of_col = as_of_col
        n = len(rows)
        for c in columns:
            vals = [r.get(c, "") for r in rows]
            filled = [v for v in vals if v != ""]
            if not filled:
                continue
            if c == as_of_col:
                continue
            if all(to_date(v) for v in filled):
                if as_of_col:
                    self.dates.append(c)
                continue
            nums = [to_number(v) for v in filled]
            if all(x is not None for x in nums) and len(set(nums)) > 2:
                xs = [x for x in nums]
                mu = sum(xs) / len(xs)
                sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / max(1, len(xs) - 1)) or 1.0
                self.numeric.append((c, mu, sd))
                continue
            counts = {}
            for v in filled:
                counts[v.lower()] = counts.get(v.lower(), 0) + 1
            if len(counts) > 0.5 * n and len(counts) > 20:
                continue   # names and ids: nearly all unique, nothing to learn across records
            keep = sorted(v for v, k in counts.items() if k >= MIN_CATEGORY)
            if len(keep) < 1 or (len(keep) == 1 and len(counts) == 1):
                continue
            self.categorical[c] = set(keep)
        for c, _, _ in self.numeric:
            self._add(f"{c}")
            self._add(f"{c} missing")
        for c in self.dates:
            self._add(f"days from {c} to {as_of_col}")
        for c, keep in sorted(self.categorical.items()):
            for v in sorted(keep):
                self._add(f"{c}={v}")
            self._add(f"{c}=other")
        self.words = []
        if texts and words:
            df = {}
            for r in rows:
                for w in set(tokens(texts.get(r["__id"], ""))):
                    df[w] = df.get(w, 0) + 1
            lo, hi = max(MIN_CATEGORY, int(0.02 * n)), 0.6 * n
            cand = sorted((w for w, k in df.items() if lo <= k <= hi), key=lambda w: (-df[w], w))
            self.words = cand[:MAX_WORDS]
            for w in self.words:
                self._add(f'note says "{w}"')
        self.word_set = set(self.words)
        self.date_stats = {}
        for c in self.dates:
            ds = [self._days(r, c) for r in rows]
            ds = [d for d in ds if d is not None]
            mu = sum(ds) / len(ds) if ds else 0.0
            sd = math.sqrt(sum((d - mu) ** 2 for d in ds) / max(1, len(ds) - 1)) if ds else 1.0
            self.date_stats[c] = (mu, sd or 1.0)

    def _add(self, name):
        self.index[name] = len(self.names)
        self.names.append(name)

    def _days(self, r, c):
        a, b = to_date(r.get(c)), to_date(r.get(self.as_of_col))
        return (b - a).days if a and b else None

    def vector(self, r, texts=None):
        x = {}
        for c, mu, sd in self.numeric:
            v = to_number(r.get(c))
            if v is None:
                x[self.index[f"{c} missing"]] = 1.0
            else:
                x[self.index[c]] = max(-6.0, min(6.0, (v - mu) / sd))
        for c in self.dates:
            d = self._days(r, c)
            if d is not None:
                mu, sd = self.date_stats[c]
                x[self.index[f"days from {c} to {self.as_of_col}"]] = max(-6.0, min(6.0, (d - mu) / sd))
        for c, keep in self.categorical.items():
            v = r.get(c, "").lower()
            if v:
                x[self.index[f"{c}={v}" if v in keep else f"{c}=other"]] = 1.0
        if self.words and texts is not None:
            for w in set(tokens(texts.get(r["__id"], ""))) & self.word_set:
                x[self.index[f'note says "{w}"']] = 1.0
        return x


def tokens(text):
    return [w for w in WORD_RE.findall(text.lower()) if w not in STOP]


# ---------------------------------------------------------------------------------------------- models

def sigmoid(z):
    return 1.0 / (1.0 + math.exp(-z)) if z > -35 else 0.0


def fit_logistic(X, y, w, p, l2, iters=200):
    """Weighted L2 logistic regression by accelerated gradient descent on sparse rows. Returns (bias, coefs)."""
    W = sum(w) or 1.0
    ybar = sum(wi * yi for wi, yi in zip(w, y)) / W
    ybar = min(max(ybar, 1e-3), 1 - 1e-3)
    b, beta = math.log(ybar / (1 - ybar)), [0.0] * p
    vb, vbeta = b, beta[:]
    lip = 0.25 * max((sum(v * v for v in x.values()) + 1.0) for x in X) + l2 / W
    step = 1.0 / lip
    t = 1.0
    for _ in range(iters):
        gb, g = 0.0, [0.0] * p
        for x, yi, wi in zip(X, y, w):
            z = vb + sum(vbeta[j] * v for j, v in x.items())
            e = wi * (sigmoid(z) - yi) / W
            gb += e
            for j, v in x.items():
                g[j] += e * v
        nb = vb - step * gb
        nbeta = [vbeta[j] - step * (g[j] + l2 / W * vbeta[j]) for j in range(p)]
        t2 = (1 + math.sqrt(1 + 4 * t * t)) / 2
        mom = (t - 1) / t2
        vb = nb + mom * (nb - b)
        vbeta = [nbeta[j] + mom * (nbeta[j] - beta[j]) for j in range(p)]
        b, beta, t = nb, nbeta, t2
    return b, beta


def solve(A, rhs):
    n = len(A)
    M = [row[:] + [rhs[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        if abs(M[c][c]) < 1e-12:
            continue
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]
                for k in range(c, n + 1):
                    M[r][k] -= f * M[c][k]
    return [M[i][n] / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0 for i in range(n)]


def fit_ridge(X, y, w, p, l2):
    """Weighted ridge regression with an unpenalised intercept, from sparse rows. Returns (bias, coefs)."""
    n = p + 1                       # index p is the intercept
    A = [[0.0] * n for _ in range(n)]
    rhs = [0.0] * n
    for x, yi, wi in zip(X, y, w):
        items = list(x.items()) + [(p, 1.0)]
        for j, vj in items:
            rhs[j] += wi * vj * yi
            row = A[j]
            for k, vk in items:
                row[k] += wi * vj * vk
    for j in range(p):
        A[j][j] += l2
    sol = solve(A, rhs)
    return sol[p], sol[:p]


def score(b, beta, x):
    return b + sum(beta[j] * v for j, v in x.items())


def loss(kind, y, pred, w):
    W = sum(w) or 1.0
    if kind == "binary":
        tot = 0.0
        for yi, pi, wi in zip(y, pred, w):
            pi = min(max(pi, 1e-4), 1 - 1e-4)
            tot -= wi * (yi * math.log(pi) + (1 - yi) * math.log(1 - pi))
        return tot / W
    return sum(wi * (yi - pi) ** 2 for yi, pi, wi in zip(y, pred, w)) / W


def brier(y, pred, w):
    W = sum(w) or 1.0
    return sum(wi * (yi - pi) ** 2 for yi, pi, wi in zip(y, pred, w)) / W


# ---------------------------------------------------------------------------------------------- engine

class Predictor:
    def __init__(self, kind, columns, as_of_col=None, baseline_by=None, texts=None):
        self.kind, self.columns, self.as_of_col = kind, columns, as_of_col
        self.baseline_by, self.texts = baseline_by, texts

    def recency(self, rows, half_life, last_rank):
        if not half_life:
            return [1.0] * len(rows)
        return [0.5 ** ((last_rank - r["__rank"]) / half_life) for r in rows]

    def fit(self, rows, ys, base_w, l2, half_life, words=True):
        rank = max(r["__rank"] for r in rows)
        w = [a * b for a, b in zip(base_w, self.recency(rows, half_life, rank))]
        feats = Features(rows, self.columns, self.as_of_col, self.texts, words)
        X = [feats.vector(r, self.texts) for r in rows]
        fit = fit_logistic if self.kind == "binary" else fit_ridge
        b, beta = fit(X, ys, w, len(feats.names), l2)
        return {"feats": feats, "b": b, "beta": beta, "l2": l2, "half_life": half_life, "w": w, "words": words}

    def predict(self, m, r):
        z = score(m["b"], m["beta"], m["feats"].vector(r, self.texts if m["words"] else None))
        return sigmoid(z) if self.kind == "binary" else z

    def baselines(self, rows, ys, w):
        """{name: function(row) -> prediction} fitted on these rows."""
        W = sum(w) or 1.0
        mean = sum(a * b for a, b in zip(w, ys)) / W
        out = {"simple average": lambda r, m=mean: m}
        if self.kind == "number":
            out["no correction"] = lambda r: 0.0 if self.relative else mean
        if self.baseline_by:
            by = {}
            for r, y, wi in zip(rows, ys, w):
                k = r.get(self.baseline_by, "").lower()
                s = by.setdefault(k, [0.0, 0.0])
                s[0] += wi * y
                s[1] += wi
            prior = 2.0   # shrink small groups toward the overall mean
            table = {k: (s[0] + prior * mean) / (s[1] + prior) for k, s in by.items()}
            out[f"average by {self.baseline_by}"] = lambda r, t=table, m=mean: t.get(r.get(self.baseline_by, "").lower(), m)
        return out


def backtest(P, rows, ys, w, folds):
    periods = sorted({r["__rank"] for r in rows})
    if len(periods) < 3:
        raise InputError("--period: need at least three distinct past periods to backtest")
    held = periods[-folds:] if len(periods) > folds else periods[1:]
    results = []
    for hp in held:
        tr = [i for i, r in enumerate(rows) if r["__rank"] < hp]
        te = [i for i, r in enumerate(rows) if r["__rank"] == hp]
        if len(tr) < 20 or not te:
            continue
        trows, tys, tw = [rows[i] for i in tr], [ys[i] for i in tr], [w[i] for i in tr]
        erows, eys, ew = [rows[i] for i in te], [ys[i] for i in te], [w[i] for i in te]
        fold = {"period": erows[0]["__period"], "train": len(tr), "test": len(te), "loss": {}, "errors": {}}
        for name, f in P.baselines(trows, tys, tw).items():
            preds = [f(r) for r in erows]
            fold["loss"][name] = loss(P.kind, eys, preds, ew)
        for words in ((False, True) if P.texts else (False,)):
            for l2 in L2_GRID:
                for hl in HALF_LIVES:
                    m = P.fit(trows, tys, tw, l2, hl, words)
                    preds = [P.predict(m, r) for r in erows]
                    key = f"model l2={l2} half_life={hl} words={words}"
                    fold["loss"][key] = loss(P.kind, eys, preds, ew)
                    fold["errors"][key] = [y - p for y, p in zip(eys, preds)]
        results.append(fold)
    if not results:
        raise InputError("backtest: no held-back period had enough earlier rows (need 20) to train on")
    return results


def choose(results):
    names = list(results[0]["loss"])
    mean = {n: sum(f["loss"][n] for f in results) / len(results) for n in names}
    models = [n for n in names if n.startswith("model")]
    bases = [n for n in names if not n.startswith("model")]
    best_model = min(models, key=lambda n: (mean[n], n))
    best_base = min(bases, key=lambda n: (mean[n], n))
    wins = sum(f["loss"][best_model] < f["loss"][best_base] for f in results)
    gain = 1 - mean[best_model] / mean[best_base] if mean[best_base] > 0 else 0.0
    beats = wins / len(results) > WIN_SHARE and gain >= MIN_GAIN
    return {"mean_loss": mean, "best_model": best_model, "best_baseline": best_base, "folds_won": wins,
            "n_folds": len(results), "gain": gain, "model_used": beats}


def run(history, open_rows, id_col, outcome, positive=None, period=None, baseline_by=None, weight=None,
        relative_to=None, as_of_col=None, features=None, exclude=(), texts=None, folds=3, seed=7):
    for i, r in enumerate(history):
        r["__id"] = r.get(id_col, str(i))
    for i, r in enumerate(open_rows):
        r["__id"] = r.get(id_col, f"open-{i}")
    kind, ys = outcome_values(history, outcome, positive, relative_to)
    keep = [i for i, y in enumerate(ys) if y is not None]
    dropped = len(history) - len(keep)
    history, ys = [history[i] for i in keep], [ys[i] for i in keep]
    if len(history) < 30:
        raise InputError(f"only {len(history)} past records with a readable outcome; need at least 30")
    hist_cols = set().union(*(r.keys() for r in history))
    open_cols = set().union(*(r.keys() for r in open_rows)) if open_rows else set()
    skip = {id_col, outcome, period, weight if kind == "binary" else None, "__id"} | set(exclude)
    if features:
        cols = [c for c in features if c in hist_cols]
    else:
        cols = sorted(c for c in hist_cols & open_cols if c not in skip and c not in AFTER_OUTCOME
                      and not c.startswith("__"))
    if weight and kind == "binary" and weight in hist_cols and weight not in cols and not features:
        cols.append(weight)   # size can matter to the outcome; it is also used to weight the loss
    # period order: the backtest holds back the latest
    if period:
        # dates count by month, so a held-back period is a month, not a single day
        keys, bad = {}, []
        for r in history + open_rows:
            k = period_key(r.get(period))
            if k is None:
                bad.append(r.get(period, ""))
                continue
            r["__key"] = k
            keys.setdefault(k, r.get(period, "")[:7] if to_date(r.get(period)) else r.get(period, ""))
        if bad:
            raise InputError(f"--period '{period}': can't order values such as {bad[:3]}")
        order = {k: i for i, k in enumerate(sorted(keys))}
        for r in history + open_rows:
            r["__rank"], r["__period"] = order[r["__key"]], keys[r["__key"]]
    else:
        for i, r in enumerate(history):
            r["__rank"] = i * 5 // len(history)
            r["__period"] = f"fifth {r['__rank'] + 1}"
        for r in open_rows:
            r["__rank"] = 5
    w = [1.0] * len(history)
    if weight and kind == "binary":
        sizes = [to_number(r.get(weight)) or 0.0 for r in history]
        avg = (sum(sizes) / len(sizes)) or 1.0
        w = [0.5 + 0.5 * min(s / avg, 4.0) for s in sizes]   # larger records count somewhat more
    P = Predictor(kind, cols, as_of_col, baseline_by, texts)
    P.relative = bool(relative_to)
    results = backtest(P, history, ys, w, folds)
    verdict = choose(results)
    l2 = float(re.search(r"l2=([\d.]+)", verdict["best_model"]).group(1))
    hl_s = re.search(r"half_life=(\S+)", verdict["best_model"]).group(1)
    hl = None if hl_s == "None" else float(hl_s)
    use_words = "words=True" in verdict["best_model"]
    model = P.fit(history, ys, w, l2, hl, use_words)
    bases = P.baselines(history, ys, model["w"])
    base_f = bases[verdict["best_baseline"]]
    rng = random.Random(seed)
    boots = []
    if kind == "binary" and verdict["model_used"]:
        for _ in range(BOOTSTRAPS):
            idx = [rng.randrange(len(history)) for _ in history]
            boots.append(P.fit([history[i] for i in idx], [ys[i] for i in idx], [w[i] for i in idx], l2, hl,
                               use_words))
    errs = sorted(e for f in results for e in f["errors"][verdict["best_model"]]) if kind == "number" else []
    feats = model["feats"]
    preds = []
    for r in open_rows:
        x = feats.vector(r, texts if model["words"] else None)
        if verdict["model_used"]:
            p = P.predict(model, r)
            contrib = sorted(((model["beta"][j] * v, feats.names[j]) for j, v in x.items()), key=lambda t: -abs(t[0]))
            drivers = [{"feature": n, "effect": round(c, 3)} for c, n in contrib[:3] if abs(c) > 1e-6]
        else:
            p = base_f(r)
            drivers = [{"feature": verdict["best_baseline"], "effect": None}]
        if kind == "binary":
            if boots:
                bs = sorted(P.predict(m, r) for m in boots)
                lo, hi = bs[int(0.1 * len(bs))], bs[int(0.9 * len(bs)) - 1]
            else:
                lo = hi = p
        else:
            lo = p + (errs[int(0.1 * len(errs))] if errs else 0.0)
            hi = p + (errs[int(0.9 * len(errs)) - 1] if errs else 0.0)
        support = similar(history, r, cols, feats)
        out = {"id": r["__id"], "prediction": p, "low": lo, "high": hi, "support": support, "drivers": drivers}
        if kind == "number" and relative_to:
            ref = to_number(r.get(relative_to))
            out["ratio"] = math.exp(p)
            if ref:
                out["value"] = ref * math.exp(p)
                out["value_low"], out["value_high"] = ref * math.exp(lo), ref * math.exp(hi)
        preds.append(out)
    total = None
    if kind == "binary" and weight and open_rows:
        sizes = [to_number(r.get(weight)) or 0.0 for r in open_rows]
        sims = []
        for _ in range(4000):
            sims.append(sum(s for s, q in zip(sizes, preds) if rng.random() < q["prediction"]))
        sims.sort()
        total = {f"p{q}": sims[int(q / 100 * (len(sims) - 1))] for q in (10, 20, 50, 80, 90)}
        total["expected"] = sum(s * q["prediction"] for s, q in zip(sizes, preds))
    drivers = []
    if verdict["model_used"]:
        drivers = [{"feature": n, "weight": round(b, 3)}
                   for b, n in sorted(zip(model["beta"], feats.names), key=lambda t: -abs(t[0]))[:12]]
    return {"kind": kind, "outcome": outcome, "positive": positive, "relative_to": relative_to,
            "records": len(history), "dropped_unreadable_outcome": dropped, "open": len(open_rows),
            "features_from": cols, "backtest": {"folds": [{k: v for k, v in f.items() if k != "errors"} for f in results],
                                                 **verdict},
            "drivers": drivers, "predictions": preds, "total": total}


def similar(history, r, cols, feats):
    """Past records that share this record's values on every categorical feature it has (its support)."""
    keys = [c for c in feats.categorical if r.get(c, "")]
    if not keys:
        return len(history)
    return sum(all(h.get(c, "").lower() == r.get(c, "").lower() for c in keys[:2]) for h in history)


# ---------------------------------------------------------------------------------------------- report

def verdict_line(res):
    bt = res["backtest"]
    unit = "log loss" if res["kind"] == "binary" else "squared error"
    mb, bb = bt["mean_loss"][bt["best_model"]], bt["mean_loss"][bt["best_baseline"]]
    if bt["model_used"]:
        return (f"The model beat the better baseline ({bt['best_baseline']}) on {bt['folds_won']} of {bt['n_folds']} "
                f"held-back periods, cutting mean {unit} from {bb:.4f} to {mb:.4f} ({bt['gain']:.0%}). Predictions "
                f"come from the model.")
    return (f"The model did NOT beat a simple baseline: {bt['best_baseline']} scored {bb:.4f} mean {unit} against "
            f"the model's {mb:.4f}, and the model won {bt['folds_won']} of {bt['n_folds']} held-back periods. "
            f"Predictions below are the baseline ({bt['best_baseline']}), not a model. The past records don't "
            f"carry enough signal for this tool to do better than an average; don't present them as a forecast model.")


def write_outputs(res, out):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "predictions.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, sort_keys=True, default=lambda v: round(v, 6) if isinstance(v, float) else v)
        fh.write("\n")
    cols = ["id", "prediction", "low", "high", "support", "drivers"]
    extra = [c for c in ("value", "value_low", "value_high") if any(c in p for p in res["predictions"])]
    with open(os.path.join(out, "predictions.csv"), "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(cols[:5] + extra + ["drivers"])
        for p in res["predictions"]:
            wr.writerow([p["id"]] + [f"{p[c]:.4f}" for c in ("prediction", "low", "high")] + [p["support"]]
                        + [f"{p[c]:.2f}" for c in extra]
                        + ["; ".join(f"{d['feature']} ({d['effect']:+.2f})" if d["effect"] is not None
                                     else d["feature"] for d in p["drivers"])])
    bt = res["backtest"]
    lines = ["# Predictions from past records", "", verdict_line(res), "",
             f"- Past records used: {res['records']} (outcome '{res['outcome']}', {res['kind']}); open records: {res['open']}.",
             f"- Features: columns both files have, minus ids and after-outcome fields: {', '.join(res['features_from']) or 'none'}.",
             "", "## Backtest (latest periods held back, each predicted from earlier ones only)", "",
             "| Held-back period | Train rows | Test rows | " + bt["best_baseline"] + " | Best model |", "|---|---|---|---|---|"]
    for f in bt["folds"]:
        lines.append(f"| {f['period']} | {f['train']} | {f['test']} | {f['loss'][bt['best_baseline']]:.4f} | "
                     f"{f['loss'][bt['best_model']]:.4f} |")
    if res["drivers"]:
        lines += ["", "## What moves the outcome most (model weights, standardised)", ""]
        lines += [f"- {d['feature']}: {d['weight']:+.3f}" for d in res["drivers"]]
    if res["total"]:
        t = res["total"]
        lines += ["", "## Weighted total that comes true (independent outcomes assumed; real spread is wider)", "",
                  f"- expected {t['expected']:,.0f}; 80% sure of at least {t['p20']:,.0f}; median {t['p50']:,.0f}; "
                  f"10%-90% {t['p10']:,.0f} to {t['p90']:,.0f}"]
    lines += ["", "Predictions with drivers and intervals: predictions.csv, predictions.json.", ""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--history", required=True, help="past records with a known outcome (CSV)")
    ap.add_argument("--open", help="open records to predict (CSV); or give --open-values")
    ap.add_argument("--open-values", help="outcome values that mean still open, comma-separated: those rows of "
                                          "--history are predicted instead of learned from ('' = blank)")
    ap.add_argument("--id", required=True, help="id column, in both files")
    ap.add_argument("--outcome", required=True, help="outcome column in the history file")
    ap.add_argument("--positive", help="the outcome value(s) that count as yes, comma-separated (yes/no outcomes)")
    ap.add_argument("--period", help="column that orders the past (quarter, month or date); latest held back")
    ap.add_argument("--baseline-by", help="column for the group-average baseline, e.g. stage")
    ap.add_argument("--weight", help="size column: larger records count somewhat more; totals use it")
    ap.add_argument("--relative-to", help="numeric outcomes: learn outcome / this column (e.g. an estimate)")
    ap.add_argument("--as-of-col", help="date column of each record's snapshot; other dates become days before it")
    ap.add_argument("--features", help="comma-separated feature columns (default: every shared column)")
    ap.add_argument("--exclude", default="", help="comma-separated columns to leave out")
    ap.add_argument("--text-col", help="column holding free text")
    ap.add_argument("--text-dir", help="folder with one text file per record, named <id>.txt")
    ap.add_argument("--folds", type=int, default=3)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        n = revops_columns.norm
        hist = read_csv(a.history)
        if a.open:
            opn = read_csv(a.open)
        elif a.open_values is not None:
            vals = {v.strip().lower().strip("'\"") for v in a.open_values.split(",")}
            opn = [r for r in hist if r.get(n(a.outcome), "").lower() in vals]
            hist = [r for r in hist if r.get(n(a.outcome), "").lower() not in vals]
        else:
            raise InputError("give --open FILE, or --open-values for the open rows of --history")
        texts = None
        ids = [r.get(n(a.id), "") for r in hist + opn]
        if a.text_dir:
            texts = read_texts(a.text_dir, ids)
        if a.text_col:
            texts = texts or {}
            for r in hist + opn:
                texts[r.get(n(a.id), "")] = texts.get(r.get(n(a.id), ""), "") + " " + r.get(n(a.text_col), "")
        res = run(hist, opn, n(a.id), n(a.outcome), a.positive, a.period and n(a.period),
                  a.baseline_by and n(a.baseline_by), a.weight and n(a.weight), a.relative_to and n(a.relative_to),
                  a.as_of_col and n(a.as_of_col), [n(c) for c in a.features.split(",")] if a.features else None,
                  {n(c) for c in a.exclude.split(",") if c}, texts, a.folds)
    except (InputError, OSError) as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 2
    write_outputs(res, a.out)
    bt = res["backtest"]
    print(json.dumps({"ok": True, "out": a.out, "kind": res["kind"], "records": res["records"], "open": res["open"],
                      "model_used": bt["model_used"], "best_baseline": bt["best_baseline"],
                      "gain_vs_baseline": round(bt["gain"], 4), "folds_won": f"{bt['folds_won']}/{bt['n_folds']}"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
