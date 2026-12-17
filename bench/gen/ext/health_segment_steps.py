#!/usr/bin/env python3
"""health_segment_steps.py compare OUT LABEL DIR_A DIR_B [...]: for each (label, A, B), one line per file: is it the same, byte
for byte, in both folders? health_matrix.json is compared as data as well, without /segments and the list of columns read."""
import json
import os
import sys


def lines(label, a, b):
    out = []
    for n in sorted({*os.listdir(a), *os.listdir(b)}):
        if n.startswith("run.") or os.path.isdir(os.path.join(a, n)) or os.path.isdir(os.path.join(b, n)):
            continue
        pair = []
        for d in (a, b):
            p = os.path.join(d, n)
            pair.append(open(p, "rb").read() if os.path.isfile(p) else None)
        out.append(f"{label}: {n}: {'only in one' if None in pair else 'same' if pair[0] == pair[1] else 'differs'}")
        if n == "health_matrix.json" and None not in pair:
            x, y = ({k: v for k, v in json.loads(t).items() if k not in ("segments", "inputs_read")} for t in pair)
            out.append(f"{label}: company-wide matrix: {'same' if x == y else 'differs in ' + ', '.join(k for k in sorted({*x, *y}) if x.get(k) != y.get(k))}")
    return out


if __name__ == "__main__":
    job, target, *rest = sys.argv[1:]
    if job != "compare" or len(rest) % 3:
        raise SystemExit(__doc__)
    found = [ln for i in range(0, len(rest), 3) for ln in lines(*rest[i:i + 3])]
    with open(target, "w", encoding="utf-8") as fh:
        fh.write("\n".join(found) + "\n")
