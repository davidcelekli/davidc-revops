#!/usr/bin/env python3
"""Regression tests from the independent review (2026-12-05), adapted to this folder.
Run: python3 -m unittest -q (from this folder).

Changed from the reviewer's version: `test_missing_group_is_not_a_peer_group` ran
`--segment-by use_case` at 50% coverage and expected success. The agreed rule is to refuse an
explicit segmentation below the coverage minimum, so it is split into a refusal test and a test
above the minimum."""

import contextlib
import csv
import io
import json
import os
import random
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import territories as T  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")


def quiet(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = T.main(argv)
    return code, buf.getvalue()


class Findings(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def run_files(self, files, *args, code=0):
        paths = {}
        for name, text in files.items():
            paths[name] = os.path.join(self.d, name)
            with open(paths[name], "w") as fh:
                fh.write(text)
        out = os.path.join(self.d, "out")
        argv = ["--accounts", paths["accounts.csv"], "--as-of", "2026-12-01", "--out", out,
                *[paths.get(a, a) for a in args]]
        got, text = quiet(argv)
        self.assertEqual(got, code, text)
        return out if code == 0 else text

    def test_held_subsidiary_does_not_make_moves_go_the_wrong_way(self):
        rows = ["account_id,owner,parent_id,potential,open_pipeline", "P,R1,,100,0", "S,R2,P,1000,5000"]
        rows += [f"a{i},R1,,100,0" for i in range(10)] + [f"b{i},R2,,100,0" for i in range(10)]
        out = self.run_files({"accounts.csv": "\n".join(rows) + "\n"})
        with open(f"{out}/moves.csv") as fh:
            moves = [r for r in csv.DictReader(fh) if r["type"] == "balance"]
        self.assertFalse([m for m in moves if m["from_rep"] == "R1" and m["to_rep"] == "R2"])

    def test_locks_file_with_unrecognised_header_is_reported_not_ignored(self):
        accts = "account_id,owner,potential\n" + "".join(f"A{i},{'R1' if i < 15 else 'R2'},100\n" for i in range(20))
        out = self.run_files({"accounts.csv": accts, "locks.csv": "account\n" + "".join(f"A{i}\n" for i in range(15))},
                             "--locks", "locks.csv")
        with open(f"{out}/moves.csv") as fh:
            moved = {r["account_id"] for r in csv.DictReader(fh) if r["action"] == "move"}
        with open(f"{out}/report.md") as fh:
            report = fh.read()
        self.assertTrue(not moved & {f"A{i}" for i in range(15)} or "lock" in report.lower() and "not read" in report.lower())

    def test_locks_file_without_any_id_column_stops(self):
        accts = "account_id,owner,potential\nA1,R1,100\n"
        text = self.run_files({"accounts.csv": accts, "locks.csv": "note\nkeep\n"}, "--locks", "locks.csv", code=1)
        self.assertIn("locks", json.loads(text)["error"])

    def test_domain_duplicate_keeps_the_owner_whatever_the_file_order(self):
        a = "account_id,domain,owner,potential\nX1,x.example,,100\nX2,x.example,R1,100\nY,y.example,R2,100\n"
        out = self.run_files({"accounts.csv": a})
        with open(f"{out}/report.md") as fh:
            self.assertIn("Unowned: 0 companies", fh.read())

    def test_day_first_column_is_parsed_day_first(self):
        p = T.Parse()
        p.prescan([{"close_date": "25/03/2026"}, {"close_date": "04/03/2026"}], ["close_date"])
        self.assertEqual(p.date("04/03/2026", "close_date").isoformat(), "2026-03-04")

    def test_percent_one_means_one_percent(self):
        self.assertAlmostEqual(T.frac(1), 0.01)

    def test_explicit_segmentation_below_coverage_is_refused(self):
        a = "account_id,owner,potential,use_case\n" + "".join(
            f"A{i},R{i % 4},{100 + i},{'' if i % 2 else 'UC' + str(i % 3)}\n" for i in range(40))
        text = self.run_files({"accounts.csv": a}, "--segment-by", "use_case", code=1)
        self.assertIn("50%", json.loads(text)["error"])

    def test_missing_group_is_not_a_peer_group(self):
        a = "account_id,owner,potential,use_case\n" + "".join(
            f"A{i},R{i % 4},{100 + i},{'' if i % 10 == 0 else 'UC' + str(i % 2)}\n" for i in range(40))
        out = self.run_files({"accounts.csv": a}, "--segment-by", "use_case")
        with open(f"{out}/balance_scorecard.csv") as fh:
            peers = {r["peer_group"] for r in csv.DictReader(fh)}
        self.assertNotIn("(missing)", peers)
        with open(f"{out}/moves.csv") as fh:
            review = [r for r in csv.DictReader(fh) if r["type"] == "missing segment value"]
        self.assertEqual(sorted(r["account_id"] for r in review), ["A0", "A10", "A20", "A30"])

    @unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "territory_history.csv")), "sample data not generated")
    def test_shuffled_history_recommends_no_segmentation(self):
        with open(os.path.join(SAMPLE, "territory_history.csv"), newline="") as fh:
            rows = list(csv.DictReader(fh))
        hits = []
        for seed in range(1, 11):
            t = [(r["outcome"], r["amount"], r["cycle_days"]) for r in rows]
            random.Random(seed).shuffle(t)
            h = os.path.join(self.d, f"h{seed}.csv")
            with open(h, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                for r, (o, a, c) in zip(rows, t):
                    w.writerow({**r, "outcome": o, "amount": a, "cycle_days": c})
            out = os.path.join(self.d, f"o{seed}")
            code, _ = quiet(["--accounts", os.path.join(SAMPLE, "territory_accounts.csv"),
                             "--reps", os.path.join(SAMPLE, "territory_reps.csv"),
                             "--history", h, "--as-of", "2026-12-01", "--out", out])
            self.assertEqual(code, 0)
            with open(os.path.join(out, "territories_summary.json")) as fh:
                s = json.load(fh)["segments"]
            hits.append(bool(s["secondary"]) or s["primary_basis"] == "outcomes")
        self.assertLessEqual(sum(hits), 1, f"{sum(hits)}/10 pure-noise histories produced a recommendation")


if __name__ == "__main__":
    unittest.main()
