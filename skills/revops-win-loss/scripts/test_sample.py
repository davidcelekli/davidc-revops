#!/usr/bin/env python3
"""The skill on its sample data: every planted finding is found, every decoy is left alone, the win rate equals
revops-pipeline-health-forecast's on the same file, and the sample data and examples/ are what the generator and the
script produce today."""

import contextlib
import csv
import filecmp
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import win_loss as wl  # noqa: E402

SKILL = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SKILL, "..", ".."))
SAMPLE = os.path.join(SKILL, "sample-data")
EXAMPLES = os.path.join(SKILL, "examples")
GENERATOR = os.path.join(ROOT, "tools", "make_win_loss_data.py")
FORECAST = os.path.join(ROOT, "skills", "revops-pipeline-health-forecast", "scripts", "pipeline_forecast.py")
OPPS = os.path.join(SAMPLE, "opportunities.csv")
ARGS = ["--opportunities", OPPS, "--stage-history", os.path.join(SAMPLE, "stage_history.csv"),
        "--interviews", os.path.join(SAMPLE, "interviews.csv"), "--battlecards", os.path.join(SAMPLE, "battlecards.csv"),
        "--config", os.path.join(SAMPLE, "config.json"), "--as-of", "2026-12-15",
        "--job-changes", os.path.join(SAMPLE, "job_changes.csv")]
OUTPUTS = ("report.md", "win_rates.csv", "loss_reasons.csv", "lost_deals.csv", "losses_by_stage.csv",
           "reason_trend.csv", "competitors.csv", "win_reasons.csv", "interviews_compare.csv", "revival.csv",
           "job_changes.csv", "win_loss_summary.json")
RATE_KEYS = ("won", "lost", "no_decision", "narrow", "broad", "used", "used_count", "used_n", "used_low", "used_high",
             "narrow_value", "broad_value")


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = wl.main(list(argv))
    return code, json.loads(buf.getvalue().strip().splitlines()[-1])


@unittest.skipUnless(os.path.isdir(SAMPLE), "sample data not alongside")
class Sample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "out")
        code, cls.res = run(*ARGS, "--out", cls.out)
        assert code == 0, cls.res
        with open(os.path.join(cls.out, "win_loss_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()
        cls.ids = [f["id"] for f in cls.s["findings"]]
        cls.by = cls.s["competitors"]["by_competitor"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def finding(self, fid):
        return [f for f in self.s["findings"] if f["id"] == fid]

    # ----- planted
    def test_win_rate(self):
        w = self.s["win_rate"]
        self.assertEqual((w["won"], w["lost"], w["no_decision"], w["used"]), (118, 188, 50, "broad"))
        self.assertEqual(w["used_count"], 0.3315)

    def test_catch_all_and_blank(self):
        q = self.s["loss_reason_quality"]
        self.assertEqual((q["blank"], q["catch_all"], q["lost"]), (19, 35, 238))
        self.assertIn("WL-LRQ-1", self.ids)

    def test_price_in_discovery(self):
        q = self.s["loss_reason_quality"]
        self.assertEqual(q["stage_mismatch"], 12)
        self.assertIn("WL-LRQ-6", self.ids)
        with open(os.path.join(self.out, "lost_deals.csv"), newline="", encoding="utf-8") as fh:
            bad = [r for r in csv.DictReader(fh) if r["fit"] == "does not fit"]
        self.assertTrue(all(r["stage_lost"] == "Discovery" and r["primary"] == "Price" for r in bad))

    def test_large_losses_without_detail(self):
        self.assertIn("WL-LRQ-5", self.ids)
        self.assertGreater(self.s["loss_reason_quality"]["detail_missing_share"], 0.2)

    def test_competitor_fill_and_unnamed(self):
        self.assertTrue(self.s["competitors"]["fill_bias"])
        self.assertEqual(len(self.s["competitors"]["competitor_reason_unnamed"]), 6)
        self.assertIn("WL-CMP-2", self.ids)

    def test_mornix_below_overall(self):
        self.assertTrue(self.by["Mornix"]["below_overall"])
        self.assertEqual([f["evidence"]["n"] for f in self.finding("WL-CMP-3")], [50])

    def test_price_shift(self):
        shifts = [s for s in self.s["reason_shifts"] if s["status"] == "shift"]
        self.assertEqual([(s["category"], s["from"], s["to"]) for s in shifts], [("Price", "2026-Q2", "2026-Q3")])

    def test_win_reasons_missing(self):
        self.assertIn("WL-WIN-1", self.ids)

    def test_battlecards(self):
        b = self.s["battlecards"]
        self.assertEqual(b["stale_falling"], ["Corvane"])
        self.assertEqual(b["missing"], ["Vantrel"])
        self.assertEqual(sorted(b["unowned_or_old"]), ["Brightlark", "Corvane", "Quillon"])
        self.assertEqual(self.by["Corvane"]["closed"], 48)    # "corvane" in lower case merged in

    def test_interviews(self):
        it = self.s["interviews"]
        self.assertEqual((it["truth_rate"]["match"], it["truth_rate"]["compared"]), (9, 30))
        self.assertEqual(len(it["competitor_said_no_decision"]), 5)
        self.assertFalse(it["indicative"])
        self.assertIn("WL-INT-1", self.ids)
        self.assertIn("WL-INT-2", self.ids)

    def test_data_problems(self):
        self.assertEqual(self.s["duplicates"], 1)
        self.assertEqual(self.s["exclusions"], {"not a deal": 2, "unqualified": 3})
        self.assertEqual(len(self.s["instruction_like"]), 2)
        notes = " ".join(self.s["notes"])
        for text in ("closed after the as-of date", "OPP-7777", "Acquired (2)", "without the words"):
            self.assertIn(text, notes)

    def test_timestamp_deal_in_q1(self):
        with open(OPPS, newline="", encoding="utf-8") as fh:
            oid = next(r["opportunity_id"] for r in csv.DictReader(fh) if "T23:30" in r["close_date"])
        deals = wl.load_deals(wl.read_table(OPPS, "opportunities")[0], set(), wl.config(), [])
        d = next(x for x in deals if x["id"] == oid)
        self.assertEqual(wl.fiscal_quarter(d["close"], 1)[0], "2026-Q1")

    def test_lost_deals_to_revisit(self):
        rv = self.s["revival"]
        self.assertEqual((rv["lost_in_scope"], rv["due"], rv["back"], rv["due_lost_at_proposal_or_later"]),
                         (318, 41, 170, 32))
        self.assertEqual(rv["by_status"], {"due": 41, "not yet": 62, "confirm the gap is closed": 12, "needs a cause": 33,
                                           "back": 170})
        self.assertEqual(rv["due_value_by_currency"], {"USD": 2041000.0})
        f = self.finding("WL-REV-1")[0]
        self.assertEqual((f["value"], len(f["evidence"]["deals"]), f["evidence"]["deals"][0]), (41, 20, "OPP-0007"))
        p = rv["payoff"]
        self.assertEqual((p["basis"], p["lost"], p["back"], p["median_months_to_return"]), ("window", 238, 115, 2.0))
        self.assertEqual((p["return_closed"], p["return_won"], p["return_win_rate"]), (88, 23, 0.2614))
        with open(os.path.join(self.out, "revival.csv"), newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["rank"] for r in rows[:3]], ["1", "2", "3"])
        self.assertTrue(all(r["status"] == "needs a cause" for r in rows if r["status"] != "back"
                            and r["loss_category"] in ("(blank)", "Catch-all", "Acquired")))
        self.assertNotIn("WL-REV-2", self.ids)           # no reps file in this run: owners who left are not assessed

    def test_champion_moves(self):
        with open(os.path.join(self.out, "job_changes.csv"), newline="", encoding="utf-8") as fh:
            got = {r["person"]: r["status"] for r in csv.DictReader(fh)}
        self.assertEqual(sorted(p for p, s in got.items() if s == "due"), ["Dana Whitcombe", "Mirela Kos", "Rafael Ostend"])
        decoys = {"Jonah Pell": "verify the move first", "Ayla Marchetti": "verify the move first",
                  "Tobias Lunde": "excluded: competitor", "Greta Holm": "too old", "Kofi Mensah": "not yet",
                  "Elin Sandvik": "not a buyer contact", "Paolo Ricci": "existing customer: tell the account owner",
                  "Hanna Berg": "already open", "Leo Varga": "no buying history"}
        self.assertEqual({p: got[p] for p in decoys}, decoys)
        self.assertEqual(self.finding("WL-REV-3")[0]["value"], 3)

    def test_every_finding_carries_its_definition_and_evidence(self):
        for f in self.s["findings"]:
            with self.subTest(f=f["id"]):
                for k in ("metric", "definition", "value", "threshold", "source", "evidence"):
                    self.assertIn(k, f)
                self.assertTrue(f["definition"] and f["source"] and f["metric"] and f["threshold"])

    # ----- decoys
    def test_budget_in_discovery_and_small_losses(self):
        with open(os.path.join(self.out, "lost_deals.csv"), newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertFalse([r for r in rows if r["primary"] == "Budget" and r["fit"] == "does not fit"])
        self.assertTrue([r for r in rows if r["primary"] == "Budget" and r["stage_lost"] == "Discovery"])

    def test_outcome_share_and_multi_not_flagged(self):
        self.assertLess(self.s["loss_reason_quality"]["outcome_share"], 0.25)
        for fid in ("WL-LRQ-2", "WL-LRQ-3", "WL-LRQ-4", "WL-LRQ-7"):
            self.assertNotIn(fid, self.ids)

    def test_competitor_decoys(self):
        self.assertFalse(self.by["Brightlark"]["below_overall"])
        self.assertEqual(self.by["Tessaro"]["battlecard_status"], "rate fell; card recent")
        self.assertEqual(self.by["Quillon"]["battlecard_status"], "card old; rate lower, within chance (earlier n=15, recent n=15)")
        self.assertTrue(self.by["Pellwick"]["shown"].startswith("too few"))
        self.assertEqual(len(self.finding("WL-CMP-3")), 1)

    def test_small_quarter_swing_not_tested(self):
        swing = [s for s in self.s["reason_shifts"] if s["from"] == "2025-Q4" and s["category"] == "Timing"]
        self.assertEqual(swing[0]["status"], "small sample: not tested")

    # ----- the same win rate as revops-pipeline-health-forecast
    @unittest.skipUnless(os.path.isfile(FORECAST), "revops-pipeline-health-forecast not alongside")
    def test_win_rate_equals_pipeline_forecast(self):
        targets = os.path.join(self.tmp, "targets.csv")
        with open(targets, "w", encoding="utf-8") as fh:
            fh.write("period,owner,target\n2026-Q4,,1000000\n")
        for as_of in (["--as-of", "2026-12-15"], [], ["--as-of", "2026-12-15", "--fiscal-year-start", "2"],
                      ["--as-of", "2026-08-20"]):
            with self.subTest(as_of=as_of):
                pf_out, wl_out = os.path.join(self.tmp, "pf"), os.path.join(self.tmp, "wl")
                subprocess.run([sys.executable, "-B", FORECAST, "--opportunities", OPPS, "--targets", targets,
                                *as_of, "--out", pf_out], check=True, capture_output=True)
                code, _ = run("--opportunities", OPPS, *as_of, "--out", wl_out)
                self.assertEqual(code, 0)
                with open(os.path.join(pf_out, "pipeline_summary.json"), encoding="utf-8") as fh:
                    pf = json.load(fh)
                with open(os.path.join(wl_out, "win_loss_summary.json"), encoding="utf-8") as fh:
                    mine = json.load(fh)
                self.assertEqual(pf["as_of"], mine["as_of"])
                self.assertEqual({k: pf["win_rate"][k] for k in RATE_KEYS}, {k: mine["win_rate"][k] for k in RATE_KEYS})

    # ----- current
    def test_examples_match_a_fresh_run(self):
        for name in OUTPUTS:
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, name), os.path.join(self.out, name), shallow=False),
                                f"examples/{name} is stale: regenerate it (see SKILL.md)")

    def test_prep_example_matches(self):
        out = os.path.join(self.tmp, "prep")
        code, _ = run("--prep", "--opportunities", OPPS, "--interviews", ARGS[5], "--out", out)
        self.assertEqual(code, 0)
        for name in ("prep.md", "prep.json", "config.proposed.json"):
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, "prep", name), os.path.join(out, name),
                                            shallow=False), f"examples/prep/{name} is stale")

    def test_outputs_carry_no_absolute_paths(self):
        for name in OUTPUTS:
            with open(os.path.join(self.out, name), encoding="utf-8") as fh:
                self.assertNotIn(ROOT, fh.read(), name)

    @unittest.skipUnless(os.path.isfile(GENERATOR), "generator not alongside")
    def test_sample_data_matches_the_generator(self):
        out = os.path.join(self.tmp, "gen")
        subprocess.run([sys.executable, "-B", GENERATOR, "--out", out], check=True, capture_output=True)
        cmp = filecmp.dircmp(SAMPLE, out)
        self.assertEqual((cmp.left_only, cmp.right_only, cmp.diff_files), ([], [], []))


@unittest.skipUnless(os.path.isdir(os.path.join(EXAMPLES, "enablement")), "sample data not alongside")
class EnablementSample(unittest.TestCase):
    def test_the_kept_run_matches_a_fresh_one(self):
        data = os.path.join(EXAMPLES, "enablement", "data")
        with tempfile.TemporaryDirectory() as out:
            code, res = run(*ARGS, "--content", os.path.join(data, "content.csv"), "--content-opens",
                            os.path.join(data, "content_opens.csv"), "--reps", os.path.join(data, "reps.csv"), "--out", out)
            self.assertEqual(code, 0, res)
            self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, "enablement", "content_usage.csv"),
                                        os.path.join(out, "content_usage.csv"), shallow=False),
                            "examples/enablement/content_usage.csv is stale: regenerate it (see SKILL.md)")


if __name__ == "__main__":
    unittest.main()
