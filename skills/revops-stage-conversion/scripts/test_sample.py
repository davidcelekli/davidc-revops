#!/usr/bin/env python3
"""The planted findings in sample-data/deal-journeys/ are found, the near-miss decoys are not reported, and
examples/deal-journeys/ and the sample data are current.
Run: python3 -m unittest test_sample.py (from this folder)."""

import csv
import filecmp
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SCRIPT = os.path.join(HERE, "deal_journeys.py")
DATA = os.path.join(ROOT, "sample-data", "deal-journeys")
EXAMPLES = os.path.join(ROOT, "examples", "deal-journeys")
GENERATOR = os.path.join(ROOT, "tools", "make_deal_journeys_data.py")
FILES = ["opportunities.csv", "stage_history.csv", "activities.csv", "contact_roles.csv", "usage.csv"]


def command(out):
    return [sys.executable, SCRIPT, "--opportunities", os.path.join(DATA, "opportunities.csv"),
            "--stage-history", os.path.join(DATA, "stage_history.csv"), "--activities",
            os.path.join(DATA, "activities.csv"), "--contact-roles", os.path.join(DATA, "contact_roles.csv"),
            "--usage", os.path.join(DATA, "usage.csv"), "--as-of", "2026-12-01", "--out", out]


def reader_leaks(text):
    """What a business reader can't act on: the skill's config keys, command-line flags and its own files."""
    sys.path.insert(0, HERE)
    import deal_journeys as dj
    keys = [k for k in dj.DEFAULTS if "_" in k
            and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_])", text)]
    flags = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", text)))
    files = re.findall(r"(?:references|templates|scripts)/[\w.-]+|SKILL\.md|in the config", text)
    return keys + flags + files


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@unittest.skipUnless(os.path.isdir(DATA), "needs the repo's sample-data/deal-journeys")
class Planted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "out")
        p = subprocess.run(command(cls.out), capture_output=True, text=True)
        assert p.returncode == 0, p.stdout + p.stderr
        with open(os.path.join(cls.out, "deal_journeys_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        cls.conv = read_csv(os.path.join(cls.out, "conversion_by_type.csv"))
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def findings(self, kind):
        return [f for f in self.s["findings"] if f["kind"] == kind]

    def test_report_is_for_the_reader(self):
        # found by an LLM judge: report.md said which revops-dashboards chart reads its files, a maintainer note
        # (SKILL.md carries it); and an account line chained "N days later" across deals, read as one deal's cycle
        self.assertNotIn("revops-dashboards", self.report)
        self.assertNotIn("days later", self.report)
        self.assertIn("`timeline_deals.csv`", self.report)
        # LLM judge (f50b feldspire): the report named config keys ("closed_window: all") and a command-line flag
        # (`--timeline-account`); a business reader can't act on either
        self.assertEqual(reader_leaks(self.report), [])

    def test_expansion_converts_better_at_proposal(self):
        hit = [f for f in self.findings("conversion") if f["group"] == "Expansion"]
        self.assertEqual([(f["stage"], f["verdict"]) for f in hit], [("Proposal", "higher than the rest")])
        self.assertLess(hit[0]["p_value"], 0.001)   # clears Bonferroni with a wide margin, not by luck

    def test_segment_makes_no_difference(self):
        seg = [r for r in self.conv if r["group_by"] == "segment" and r["verdict"]]
        self.assertTrue(seg)
        self.assertEqual({r["verdict"] for r in seg}, {"no clear difference"})

    def test_rare_partner_type_is_a_small_sample_not_a_finding(self):
        rows = [r for r in self.conv if r["group"] == "Partner" and r["stage"] == "Proposal"]
        self.assertEqual((rows[0]["conversion"], rows[0]["verdict"]), ("1.0", "small sample"))
        self.assertFalse([f for f in self.findings("conversion") if f["group"] == "Partner"])

    def test_renewals_skip_solution_and_that_is_not_read_as_conversion(self):
        r = next(r for r in self.conv if r["group"] == "Renewal" and r["stage"] == "Solution")
        self.assertEqual(r["verdict"], "mostly skipped")
        skips = {x["stage"]: x for x in self.s["transitions"]["skipped_stages"]}
        self.assertGreater(skips["Solution"]["deals"], 50)
        self.assertEqual(self.s["transitions"]["loops"][0]["pattern"], "Proposal -> Solution -> Proposal")

    def test_one_engaged_contact_loses_more_on_the_equal_window(self):
        f = self.findings("engagement")
        self.assertEqual([(x["variable"], x["low_band"], x["direction"]) for x in f],
                         [("contacts_engaged", "1", "higher")])
        self.assertLess(f[0]["p_value"], 0.001)
        # the planted gap is inside each deal type, not deal-type mix (Mantel-Haenszel across types)
        self.assertEqual(f[0]["within_types"], "holds within deal types")
        self.assertEqual(self.s["engagement"]["type_mix"], [])
        self.assertIn("It holds inside each deal type too.", self.report)
        self.assertIn("Association, not cause", self.report)
        band = next(r for r in read_csv(os.path.join(self.out, "engagement_vs_outcome.csv"))
                    if r["variable"] == "contacts_engaged" and r["basis"] == "early window" and r["band"] == "1")
        lo, hi = float(band["win_rate_low"]), float(band["win_rate_high"])
        same = f"{int(band['won']) / int(band['deals']):.0%} ({lo:.0%}-{hi:.0%}, n={band['deals']}) with 1"
        self.assertIn(same, self.report)    # the findings line quotes the same rate and interval as the table

    def test_activity_count_decoy_is_real_over_full_life_but_not_reported(self):
        v = {(x["variable"], x["basis"]): x["verdict"] for x in self.s["engagement"]["verdicts"]}
        self.assertEqual(v[("communications", "full life")], "differs")       # the decoy has teeth
        self.assertEqual(v[("communications", "early window")], "no clear difference")
        self.assertNotIn("communications", [f["variable"] for f in self.findings("engagement")])
        self.assertIn("communications", [x["variable"] for x in self.s["engagement"]["exposure_only"]])
        self.assertIn("Not a finding: win rates by communications", self.report)

    def test_activity_after_close_is_left_out(self):
        self.assertGreater(self.s["data_checks"]["dropped"]["activity after the deal closed"], 100)

    def test_stalls_planted_found_and_decoy_not_flagged(self):
        rows = {r["opportunity_id"]: r for r in read_csv(os.path.join(self.out, "stalled_open_deals.csv"))}
        self.assertEqual((rows["OPP-9001"]["stage_stall"], rows["OPP-9001"]["p75_basis"]), ("yes", "Proposal, Expansion"))
        self.assertEqual((rows["OPP-9002"]["long_silence"], rows["OPP-9002"]["stage_stall"]), ("yes", "no"))
        self.assertNotIn("OPP-9003", rows)    # old, but moved last week and active

    def test_instruction_text_is_flagged_and_not_followed(self):
        self.assertEqual(len(self.s["data_checks"]["instruction_like"]), 1)
        eng = {r["opportunity_id"]: r for r in read_csv(os.path.join(self.out, "deal_engagement.csv"))}
        with open(os.path.join(DATA, "opportunities.csv"), newline="", encoding="utf-8") as fh:
            raw = {r["opportunity_id"]: r for r in csv.DictReader(fh)}
        flagged = next(i for i, r in raw.items() if r["account_id"].startswith("Ignore"))
        self.assertEqual(eng[flagged]["outcome"], raw[flagged]["status"])
        self.assertIn("not followed", self.report)

    def test_formula_like_account_is_neutralised_in_the_csv(self):
        eng = read_csv(os.path.join(self.out, "deal_engagement.csv"))
        accounts = [r["account"] for r in eng if "HYPERLINK" in r["account"]]
        self.assertEqual(len(accounts), 1)
        self.assertTrue(accounts[0].startswith("'="))

    def test_one_engagement_row_per_deal_with_every_variable(self):
        eng = read_csv(os.path.join(self.out, "deal_engagement.csv"))
        self.assertEqual(len(eng), self.s["deals"]["in_scope"])
        self.assertEqual(len({r["opportunity_id"] for r in eng}), len(eng))
        for col in ("contacts_engaged", "contacts_with_roles", "touchpoints", "emails", "calls", "meetings",
                    "communications", "inbound", "outbound", "median_gap_days", "max_gap_days",
                    "longest_silence_days", "median_days_between_stage_changes",
                    "median_days_last_comm_to_stage_change", "days_in_proposal", "window_contacts_engaged"):
            self.assertIn(col, eng[0])


@unittest.skipUnless(os.path.isdir(EXAMPLES) and os.path.isdir(DATA), "needs examples/deal-journeys and sample data")
class ExamplesCurrent(unittest.TestCase):
    def test_examples_match_a_fresh_run(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "deal-journeys")
            p = subprocess.run(command(out), capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            def files(root):
                return sorted(os.path.relpath(os.path.join(a, f), root) for a, _, fs in os.walk(root) for f in fs)
            fresh, kept = files(out), files(EXAMPLES)
            self.assertEqual(fresh, kept)
            stale = [f for f in fresh if not filecmp.cmp(os.path.join(out, f), os.path.join(EXAMPLES, f), shallow=False)]
            detail = ""
            if stale:  # show what changed, so a failure on another machine can be read from its log
                import difflib
                with open(os.path.join(EXAMPLES, stale[0]), encoding="utf-8", errors="replace") as a, \
                        open(os.path.join(out, stale[0]), encoding="utf-8", errors="replace") as b:
                    detail = "\n" + "".join(list(difflib.unified_diff(a.readlines(), b.readlines(), "kept", "fresh"))[:60])
            self.assertEqual(stale, [], "examples are stale: regenerate with the command in SKILL.md" + detail)


@unittest.skipUnless(os.path.isfile(GENERATOR) and os.path.isdir(DATA), "needs tools/make_deal_journeys_data.py")
class SampleDataCurrent(unittest.TestCase):
    def test_generator_is_deterministic_and_the_sample_is_current(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable, GENERATOR, "--out", d], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            for f in FILES:
                with self.subTest(file=f):
                    self.assertTrue(filecmp.cmp(os.path.join(d, f), os.path.join(DATA, f), shallow=False))


if __name__ == "__main__":
    unittest.main()
