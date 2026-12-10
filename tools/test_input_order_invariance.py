#!/usr/bin/env python3
"""The skills' answers do not depend on how the input files happen to be sorted.

A CRM export can come out in any row and column order, with a byte-order mark or Windows line endings,
upper-case or space-padded headers, every field quoted, blank lines at the end, or a custom column no skill
knows about, depending on who exported it and how. None of that is information, so each skill's summary
must come out the same (a skill may still list the unknown column as unrecognised). Each case runs a skill
on the sample data, then on a reordered or reformatted copy, and compares the summaries.
Run: python3 -m unittest tools/test_input_order_invariance.py   (a few minutes)
"""

import csv
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "sample-data")

SKILLS = {
    "icp-scoring": ("skills/revops-icp-scoring/scripts/icp_score.py",
                    {"--customers": "customers.csv", "--prospects": "prospects.csv", "--lost": "lost_deals.csv"},
                    [], "icp_model.json"),
    "deal-desk": ("skills/revops-deal-desk/scripts/deal_check.py",
                  {"--deals": "deals.csv", "--price-book": "price_book.csv", "--invoices": "invoices.csv"},
                  ["--as-of", "2026-11-30"], "deal_desk_summary.json"),
    "territories": ("skills/revops-territories/scripts/territories.py",
                    {"--accounts": "territory_accounts.csv", "--reps": "territory_reps.csv",
                     "--history": "territory_history.csv"},
                    ["--target", "30000000", "--as-of", "2026-12-01"], "territories_summary.json"),
    "pipeline-forecast": ("skills/revops-pipeline-health-forecast/scripts/pipeline_forecast.py",
                          {"--opportunities": "pipeline_opportunities.csv", "--targets": "pipeline_targets.csv",
                           "--stage-history": "pipeline_stage_history.csv",
                           "--forecast-calls": "pipeline_forecast_calls.csv"},
                          ["--as-of", "2026-11-30"], "pipeline_summary.json"),
    "data-audit": ("skills/revops-crm-data-audit/scripts/data_audit.py",
                   {"--opportunities": "crm_opportunities.csv", "--accounts": "crm_accounts.csv",
                    "--contacts": "crm_contacts.csv"},
                   ["--as-of", "2026-11-30"], "audit_summary.json"),
}


def shuffle_rows(rows):
    body = rows[1:]
    random.Random(20261210).shuffle(body)
    return [rows[0]] + body, {}


def reverse_columns(rows):
    return [r[::-1] for r in rows], {}


def upper_case_headers(rows):
    return [[h.upper() for h in rows[0]]] + rows[1:], {}


def padded_headers(rows):
    return [[f" {h} " for h in rows[0]]] + rows[1:], {}


EXTRA_COLUMN = "Internal Notes"


def extra_column(rows):
    """A column no skill knows about, as CRMs add custom fields to every export.

    Skills that list the columns they did not recognise will name it, which is right: the comparison
    removes that one name (see without_extra_column) and nothing else.
    """
    return [rows[0] + [EXTRA_COLUMN]] + [r + ["see call notes"] for r in rows[1:]], {}


def trailing_blank_rows(rows):
    return rows, {"trailer": "\n\n"}


def every_field_quoted(rows):
    return rows, {"quoting": csv.QUOTE_ALL}


TRANSFORMS = {
    "rows shuffled": shuffle_rows,
    "columns reversed": reverse_columns,
    "BOM": lambda rows: (rows, {"encoding": "utf-8-sig"}),
    "CRLF": lambda rows: (rows, {"lineterminator": "\r\n"}),
    "BOM and CRLF": lambda rows: (rows, {"encoding": "utf-8-sig", "lineterminator": "\r\n"}),
    "upper-case headers": upper_case_headers,
    "padded headers": padded_headers,
    "extra unknown column": extra_column,
    "trailing blank rows": trailing_blank_rows,
    "every field quoted": every_field_quoted,
    "unchanged": lambda rows: (rows, {}),
}
VARIANTS = [t for t in TRANSFORMS if t != "unchanged"]


def without_paths(o):
    """Drop what legitimately differs between runs: where the input and output files live."""
    if isinstance(o, dict):
        return {k: without_paths(v) for k, v in o.items() if k not in ("out", "inputs", "input_files")}
    if isinstance(o, list):
        return [without_paths(x) for x in o]
    if isinstance(o, float):
        return round(o, 9)
    return o


def _spellings(name):
    low = name.strip().lower()
    return {name, low, low.replace(" ", "_"), low.replace(" ", "")}


def without_extra_column(o, names=_spellings(EXTRA_COLUMN)):
    """Remove reports of the injected column: the name in a list, and lists or entries left empty by it."""
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            v2 = without_extra_column(v, names)
            if isinstance(v, list) and v and v2 == []:
                continue
            out[k] = v2
        return out
    if isinstance(o, list):
        return [without_extra_column(x, names) for x in o if not (isinstance(x, str) and x in names)]
    return o


def first_difference(a, b, path="$"):
    if type(a) is not type(b):
        return f"{path}: {a!r:.80} vs {b!r:.80}"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            d = first_difference(a.get(k), b.get(k), f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: {len(a)} items vs {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_difference(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if a == b else f"{path}: {a!r:.80} vs {b!r:.80}"


def run_skill(name, transform, tmp):
    script, files, extra, summary = SKILLS[name]
    folder = os.path.join(tmp, f"{name}-{transform}".replace(" ", "_"))
    os.makedirs(folder)
    args = [sys.executable, os.path.join(ROOT, script)]
    for flag, fname in files.items():
        with open(os.path.join(SAMPLE, fname), newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))
        rows, fmt = TRANSFORMS[transform](rows)
        path = os.path.join(folder, fname)
        with open(path, "w", newline="", encoding=fmt.get("encoding", "utf-8")) as fh:
            csv.writer(fh, lineterminator=fmt.get("lineterminator", "\n"),
                       quoting=fmt.get("quoting", csv.QUOTE_MINIMAL)).writerows(rows)
            fh.write(fmt.get("trailer", ""))
        args += [flag, path]
    out = os.path.join(folder, "out")
    p = subprocess.run(args + extra + ["--out", out], capture_output=True, text=True)
    if p.returncode:
        raise AssertionError(f"{name} failed on {transform}: {(p.stdout + p.stderr)[-400:]}")
    with open(os.path.join(out, summary), encoding="utf-8") as fh:
        return without_paths(json.load(fh))


class InputOrderInvariance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.baseline = {}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def base(self, name):
        if name not in self.baseline:
            self.baseline[name] = run_skill(name, "unchanged", self.tmp.name)
        return self.baseline[name]

    def test_every_skill_gives_the_same_answer_however_the_file_is_ordered(self):
        for name in SKILLS:
            for transform in VARIANTS:
                with self.subTest(skill=name, input=transform):
                    got, want = run_skill(name, transform, self.tmp.name), self.base(name)
                    if transform == "extra unknown column":
                        got, want = without_extra_column(got), without_extra_column(want)
                    self.assertIsNone(first_difference(want, got))

    def test_the_comparison_can_fail(self):
        a = {"backtest": {"retention_gap": 0.339}, "out": "/tmp/a"}
        b = {"backtest": {"retention_gap": 0.341}, "out": "/tmp/b"}
        self.assertEqual(first_difference(without_paths(a), without_paths(b)), "$.backtest.retention_gap: 0.339 vs 0.341")
        self.assertIsNone(first_difference(without_paths(a), without_paths(dict(a, out="/elsewhere"))))

    def test_only_the_injected_column_is_forgiven(self):
        base = {"unmatched_columns": {"deals": ["region_code"]}, "columns_not_recognised": ["x"]}
        extra = {"unmatched_columns": {"deals": ["region_code"], "calls": ["internal_notes"]},
                 "columns_not_recognised": ["x", "Internal Notes"]}
        self.assertIsNone(first_difference(without_extra_column(base), without_extra_column(extra)))
        other = {"unmatched_columns": {"deals": ["region_code"], "calls": ["owner_email"]},
                 "columns_not_recognised": ["x"]}
        self.assertIsNotNone(first_difference(without_extra_column(base), without_extra_column(other)))


if __name__ == "__main__":
    unittest.main()
