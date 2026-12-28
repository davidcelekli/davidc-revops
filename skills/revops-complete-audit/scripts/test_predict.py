"""predict.py: learns from past records, backtests on held-back periods, and admits when an average does as well.
Synthetic records only."""
import csv
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import predict  # noqa: E402

QUARTERS = [f"{y}-Q{q}" for y in (2024, 2025) for q in (1, 2, 3, 4)]


def deals(n, signal=True, seed=3, quarters=QUARTERS):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        seg = rng.choice(["alpha", "beta"])
        size = rng.choice([10000, 20000, 40000])
        p = (0.75 if seg == "alpha" else 0.2) if signal else 0.4
        won = rng.random() < p
        rows.append({"deal": f"D{i}", "quarter": quarters[i * len(quarters) // n], "segment": seg,
                     "stage": rng.choice(["Proposal", "Negotiation"]), "amount": str(size),
                     "rep": rng.choice(["Ann", "Bo", "Cy"]), "closed_on": "2025-01-01",
                     "outcome": "won" if won else rng.choice(["lost", "slipped"])})
    return rows


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


class Binary(unittest.TestCase):
    def test_learns_a_real_signal_and_explains_it(self):
        hist = deals(320)
        opn = [{k: v for k, v in r.items() if k not in ("outcome", "closed_on")} for r in deals(40, seed=9)]
        res = predict.run(hist, opn, "deal", "outcome", "won", "quarter", "stage", "amount")
        self.assertTrue(res["backtest"]["model_used"], res["backtest"])
        by = {r["deal"]: r["segment"] for r in opn}
        a = [p["prediction"] for p in res["predictions"] if by[p["id"]] == "alpha"]
        b = [p["prediction"] for p in res["predictions"] if by[p["id"]] == "beta"]
        self.assertGreater(min(a), max(b))
        self.assertTrue(any("segment=" in d["feature"] for d in res["predictions"][0]["drivers"]))
        for p in res["predictions"]:
            self.assertLessEqual(p["low"], p["high"])
        self.assertLessEqual(res["total"]["p10"], res["total"]["p90"])

    def test_says_plainly_when_an_average_does_as_well(self):
        hist = deals(320, signal=False)
        opn = [{k: v for k, v in r.items() if k != "outcome"} for r in deals(30, signal=False, seed=5)]
        res = predict.run(hist, opn, "deal", "outcome", "won", "quarter")
        self.assertFalse(res["backtest"]["model_used"])
        preds = {round(p["prediction"], 9) for p in res["predictions"]}
        self.assertEqual(len(preds), 1, "the baseline, not a model, when the model loses")
        self.assertIn("did NOT beat", predict.verdict_line(res))

    def test_backtest_holds_back_the_latest_periods_and_trains_on_earlier_only(self):
        res = predict.run(deals(320), [], "deal", "outcome", "won", "quarter", folds=3)
        folds = res["backtest"]["folds"]
        self.assertEqual([f["period"] for f in folds], QUARTERS[-3:])
        self.assertEqual([f["train"] for f in folds], [200, 240, 280])

    def test_columns_recorded_after_the_outcome_never_become_features(self):
        hist = deals(200)
        for r in hist:
            r["loss_reason"] = "price" if r["outcome"] != "won" else ""
        opn = [{k: v for k, v in r.items() if k != "outcome"} for r in deals(10, seed=2)]
        for r in opn:
            r["loss_reason"] = ""
        res = predict.run(hist, opn, "deal", "outcome", "won", "quarter")
        self.assertNotIn("closed_on", res["features_from"])   # only in the history file... and after the outcome
        self.assertNotIn("loss_reason", res["features_from"])
        self.assertNotIn("outcome", res["features_from"])

    def test_unclear_positive_value_is_asked_not_guessed(self):
        hist = deals(60)
        for r in hist:
            r["outcome"] = {"won": "A", "lost": "B", "slipped": "C"}[r["outcome"]]
        with self.assertRaises(predict.InputError):
            predict.run(hist, [], "deal", "outcome", None, "quarter")


class Number(unittest.TestCase):
    def test_learns_how_far_off_an_estimate_runs(self):
        rng = random.Random(4)
        hist = []
        for i in range(240):
            kind = rng.choice(["school", "plant"])
            est = rng.randint(100, 400)
            final = est * (1.4 if kind == "plant" else 1.0) * rng.uniform(0.95, 1.05)
            hist.append({"project": f"P{i}", "started": f"2025-{1 + i * 12 // 240:02d}-01", "kind": kind,
                         "estimate": str(est), "hours_at_the_end": f"{final:.0f}"})
        opn = [{"project": "X1", "started": "2026-01-01", "kind": "plant", "estimate": "200"},
               {"project": "X2", "started": "2026-01-01", "kind": "school", "estimate": "200"}]
        res = predict.run(hist, opn, "project", "hours_at_the_end", period="started", relative_to="estimate")
        self.assertTrue(res["backtest"]["model_used"])
        v = {p["id"]: p["value"] for p in res["predictions"]}
        self.assertAlmostEqual(v["X1"], 280, delta=20)
        self.assertAlmostEqual(v["X2"], 200, delta=15)
        self.assertIn("no correction", res["backtest"]["mean_loss"])   # the estimate as it stands is a baseline


class Cli(unittest.TestCase):
    def test_one_file_split_by_open_values_writes_all_outputs(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        rows = deals(300)
        for r in rows[-20:]:
            r["outcome"] = "open"
        path = write(os.path.join(d, "deals.csv"), rows)
        r = subprocess.run([sys.executable, os.path.join(HERE, "predict.py"), "--history", path, "--open-values",
                            "open", "--id", "deal", "--outcome", "outcome", "--positive", "won", "--period",
                            "quarter", "--weight", "amount", "--out", os.path.join(d, "out")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        head = json.loads(r.stdout)
        self.assertEqual(head["open"], 20)
        for f in ("predictions.csv", "predictions.json", "report.md"):
            self.assertTrue(os.path.isfile(os.path.join(d, "out", f)))
        with open(os.path.join(d, "out", "report.md"), encoding="utf-8") as fh:
            self.assertIn("held-back", fh.read())

    def test_too_few_periods_is_a_clear_error(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        rows = deals(100, quarters=["2025-Q1", "2025-Q2"])
        path = write(os.path.join(d, "deals.csv"), rows)
        r = subprocess.run([sys.executable, os.path.join(HERE, "predict.py"), "--history", path, "--open", path,
                            "--id", "deal", "--outcome", "outcome", "--positive", "won", "--period", "quarter",
                            "--out", os.path.join(d, "out")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("three distinct past periods", r.stdout)


if __name__ == "__main__":
    unittest.main()
