#!/usr/bin/env python3
"""Signal against noise for a line chart: an XmR (individuals and moving range) chart.

Limits are mean ± 2.66 × the mean moving range (2.66 = 3 / d2, d2 = 1.128 for ranges of two points). A point
outside the limits, or 8 points in a row on one side of the mean (a Western Electric run rule), is a signal; anything
else is within normal variation. Under MIN_POINTS points nothing is judged. Mirrors xmr() in assets/dashboard.js.
"""

XMR_FACTOR = 2.66   # [pack default] 3 / d2 for n = 2 (Wheeler's XmR constant)
RUN_LENGTH = 8      # [pack default] one of the Western Electric run rules
MIN_POINTS = 8      # [pack default] fewer points than this give no verdict


def xmr(values):
    vals = [float(v) for v in values]
    n = len(vals)
    if n < MIN_POINTS:
        return {"mean": None, "lo": None, "hi": None, "outside": [], "run": [], "verdict": "too few points", "n": n}
    mean = sum(vals) / n
    mr = sum(abs(b - a) for a, b in zip(vals, vals[1:])) / (n - 1)
    lo, hi = mean - XMR_FACTOR * mr, mean + XMR_FACTOR * mr
    outside = [i for i, v in enumerate(vals) if v > hi or v < lo]
    run, start = set(), 0
    for i in range(1, n + 1):
        side = lambda k: (vals[k] > mean) - (vals[k] < mean)
        if i == n or side(i) != side(start) or side(i) == 0:
            if side(start) != 0 and i - start >= RUN_LENGTH:
                run.update(range(start, i))
            start = i
    return {"mean": mean, "lo": lo, "hi": hi, "outside": outside, "run": sorted(run),
            "verdict": "change" if outside or run else "within normal variation", "n": n}


def finding(res, labels=None):
    """One sentence for the chart's note: what the limits say, and the only grounds for calling a change."""
    if res["verdict"] == "too few points":
        return f"Signal check (XmR): {res['n']} points, under {MIN_POINTS}, so no limits are drawn."
    if res["verdict"] != "change":
        return "Signal check (XmR): within normal variation; no point is outside the limits and no 8 in a row sit on one side of the mean."
    name = (lambda i: str(labels[i])) if labels else (lambda i: f"point {i + 1}")
    bits = []
    if res["outside"]:
        bits.append(f"{len(res['outside'])} point{'s' if len(res['outside']) != 1 else ''} outside the limits "
                    f"({', '.join(name(i) for i in res['outside'][:4])})")
    if res["run"]:
        bits.append(f"a run of {RUN_LENGTH}+ on one side of the mean from {name(res['run'][0])}")
    return "Signal check (XmR): a change: " + " and ".join(bits) + "."
