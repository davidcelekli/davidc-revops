"""Report review fixes: the report is for the human reader and never contradicts its own numbers.
Each class is one finding from an independent review of report.md."""
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import icp_score as m  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
EXAMPLES = os.path.join(HERE, "..", "..", "..", "examples", "icp-scoring")
HAS_SAMPLE = os.path.exists(os.path.join(SAMPLE, "customers.csv"))


def run(out, *extra, config=None):
    cmd = [sys.executable, os.path.join(HERE, "icp_score.py"), "--customers", os.path.join(SAMPLE, "customers.csv"),
           "--prospects", os.path.join(SAMPLE, "prospects.csv"), "--lost", os.path.join(SAMPLE, "lost_deals.csv"),
           "--out", out, *extra]
    if config is not None:
        path = os.path.join(out + "-config.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)
        cmd += ["--config", path]
    return subprocess.run(cmd, capture_output=True, text=True)


def read(out, name="report.md"):
    with open(os.path.join(out, name), encoding="utf-8") as fh:
        return json.load(fh) if name.endswith(".json") else fh.read()


def section(text, heading):
    return text.split(heading)[1].split("\n## ")[0]


@unittest.skipUnless(HAS_SAMPLE, "sample data not generated")
class NoAgentText(unittest.TestCase):
    """1. Text meant for the agent stays out of the report (it lives in SKILL.md)."""

    def test_no_agent_instructions(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run(d).returncode, 0)
            texts = [read(d)]
        with open(os.path.join(EXAMPLES, "report.md"), encoding="utf-8") as fh:
            texts.append(fh.read())
        for text in texts:
            self.assertNotIn("SKILL.md", text)
            self.assertNotIn("The agent turns", text)
            self.assertNotIn("the agent adds", text)
            self.assertNotIn("say so in the report", text)
            self.assertIn("## Recommendation candidates", text)   # the heading SKILL.md points to stays


class Currency(unittest.TestCase):
    """2a. Deal sizes carry the run's currency: $, € or £ as a sign, another ISO code before the figure,
    no sign when the data mixes currencies."""

    def test_signs_and_codes(self):
        self.assertEqual(m.money(61540.4, {"code": "USD"}), "$61,540")
        self.assertEqual(m.money(61540, {"code": "EUR"}), "€61,540")
        self.assertEqual(m.money(61540, {"code": "GBP"}), "£61,540")
        self.assertEqual(m.money(61540, {"code": "CAD"}), "CAD 61,540")
        self.assertEqual(m.money(61540, {"code": None, "mixed": True}), "61,540")
        self.assertEqual(m.money(61540, {"code": None, "mixed": False}), "$61,540")   # not stated: $, and said so

    def test_resolve_from_column_signs_flag(self):
        self.assertEqual(m.resolve_currency([{"currency": "eur", "arr": "100"}])["code"], "EUR")
        got = m.resolve_currency([{"arr": "£12,000"}, {"amount": "£900"}])
        self.assertEqual((got["code"], got["source"]), ("GBP", "amount signs"))
        got = m.resolve_currency([{"arr": "€1,000"}, {"amount": "£900"}])
        self.assertEqual((got["code"], got["mixed"]), (None, True))
        got = m.resolve_currency([{"arr": "€1,000"}], "cad")
        self.assertEqual((got["code"], got["conflict"]), ("CAD", ["EUR"]))
        got = m.resolve_currency([{"arr": "1000"}])
        self.assertEqual((got["code"], got["source"], got["mixed"]), (None, "not stated", False))

    def test_signed_amounts_parse(self):
        self.assertEqual(m.num("£12,000"), 12000.0)
        self.assertEqual(m.num("€1,250.5"), 1250.5)
        self.assertEqual(m.num("12000 EUR"), 12000.0)
        self.assertEqual(m.num("CAD 900"), 900.0)
        self.assertEqual(m.num("$1,000"), 1000.0)
        self.assertEqual(m.num("CA$1,000"), 1000.0)
        self.assertEqual(m.num("12%"), 12.0)

    @unittest.skipUnless(HAS_SAMPLE, "sample data not generated")
    def test_report_and_model_carry_the_currency(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run(os.path.join(d, "a"), "--currency", "CAD").returncode, 0)
            text, model = read(os.path.join(d, "a")), read(os.path.join(d, "a"), "icp_model.json")
            line = next(x for x in text.splitlines() if x.startswith("- Median won deal size by tier:"))
            self.assertRegex(line, r"Tier 1 CAD [\d,]+, Tier 2 CAD [\d,]+, Tier 3 CAD [\d,]+")
            self.assertEqual(model["currency"], "CAD")
            self.assertEqual(model["currency_check"]["source"], "--currency")
            self.assertIn("Amounts are in CAD (from the currency given for this run)", text)

            self.assertEqual(run(os.path.join(d, "b"), config={"currency": "EUR"}).returncode, 0)
            text, model = read(os.path.join(d, "b")), read(os.path.join(d, "b"), "icp_model.json")
            self.assertRegex(text, r"Median won deal size by tier: Tier 1 €[\d,]+")
            self.assertEqual((model["currency"], model["currency_check"]["source"]), ("EUR", "config"))

            self.assertEqual(run(os.path.join(d, "c")).returncode, 0)
            text, model = read(os.path.join(d, "c")), read(os.path.join(d, "c"), "icp_model.json")
            self.assertRegex(text, r"Median won deal size by tier: Tier 1 \$[\d,]+")
            self.assertIn("No currency stated", text)
            self.assertIsNone(model["currency"])

            bad = run(os.path.join(d, "d"), "--currency", "euros")
            self.assertEqual(bad.returncode, 1)
            self.assertIn("three-letter ISO code", bad.stdout)

    @unittest.skipUnless(HAS_SAMPLE, "sample data not generated")
    def test_mixed_currencies_show_no_sign(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(SAMPLE, "customers.csv")
            with open(src, newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            for i, r in enumerate(rows):
                r["currency"] = "EUR" if i % 2 else "GBP"
            cust = os.path.join(d, "customers.csv")
            with open(cust, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            out = os.path.join(d, "o")
            p = subprocess.run([sys.executable, os.path.join(HERE, "icp_score.py"), "--customers", cust,
                                "--prospects", os.path.join(SAMPLE, "prospects.csv"),
                                "--lost", os.path.join(SAMPLE, "lost_deals.csv"), "--out", out],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            text = read(out)
            self.assertRegex(text, r"Median won deal size by tier: Tier 1 \d")
            self.assertIn("2 currencies", text)
            row = next(x for x in text.splitlines() if x.startswith("| customers |"))
            self.assertNotIn("currency", row)   # an optional column, never listed as missing


class WinRateWording(unittest.TestCase):
    """2c. A rise smaller than the margin is reported as a rise, with its size, never as "does not rise"."""

    def test_small_rise_is_a_rise(self):
        s = m.win_rate_line("Win rate, leaving out situational losses (competitor, timing)", 0.057, 0.10)
        self.assertNotIn("NO", s)
        self.assertNotIn("does not rise", s)
        self.assertIn("+6 points", s)
        self.assertIn("under the 10-point margin", s)

    def test_no_rise_and_full_rise(self):
        self.assertIn("does not rise", m.win_rate_line("Win rate", -0.03, 0.10))
        self.assertIn("does not rise", m.win_rate_line("Win rate", 0.0, 0.10))
        s = m.win_rate_line("Win rate", 0.136, 0.10)
        self.assertIn("+14 points", s)
        self.assertIn("at least the 10-point margin", s)
        self.assertIn("not enough data", m.win_rate_line("Win rate", None, 0.10))

    def test_raw_sentence_follows_the_gap(self):
        self.assertNotIn("does not rise", m.raw_win_sentence(0.06, 0.10))
        self.assertIn("rises 6 points", m.raw_win_sentence(0.06, 0.10))
        self.assertIn("does not rise", m.raw_win_sentence(-0.01, 0.10))
        self.assertNotIn("does not rise", m.raw_win_sentence(None, 0.10))

    @unittest.skipUnless(HAS_SAMPLE, "sample data not generated")
    def test_model_keeps_the_flags_and_adds_the_gaps(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run(d).returncode, 0)
            bt = read(d, "icp_model.json")["backtest"]
            t1, t3 = bt["tiers"][0], bt["tiers"][-1]
            self.assertAlmostEqual(bt["raw_win_rate_gap"], round(t1["win_rate"] - t3["win_rate"], 3))
            self.assertAlmostEqual(bt["fit_win_rate_gap"],
                                   round(t1["win_rate_fit_losses_only"] - t3["win_rate_fit_losses_only"], 3))
            self.assertIn("raw_win_rate_rises_with_tier", bt)
            self.assertIn("fit_win_rate_rises_with_tier", bt)
            self.assertNotIn("rises with each tier", read(d))   # each check is Tier 1 against Tier 3


@unittest.skipUnless(HAS_SAMPLE, "sample data not generated")
class LoweredFloor(unittest.TestCase):
    """2b and 2d. With the IV floor lowered the attribute table says so, and a passed backtest is never
    described as one that did not validate the tiers."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "o")
        cls.proc = run(cls.out, config={"iv_keep": 5.0})
        cls.text, cls.model = read(cls.out), read(cls.out, "icp_model.json")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_setup_is_the_reviewed_shape(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout)
        self.assertTrue(self.model["iv_floor_lowered"])
        self.assertEqual(self.model["backtest"]["verdict"], "passed")

    def test_kept_line_states_the_floor_used(self):
        kept = next(x for x in self.text.splitlines() if x.startswith("Kept:"))
        self.assertNotIn("Kept: IV of at least 5", kept)
        self.assertIn("IV of at least 0.02", kept)
        self.assertIn("lowered from 5", kept)
        self.assertEqual(self.model["attributes_below_iv_keep"], len(self.model["attributes"]))

    def test_passed_backtest_is_not_called_unvalidated(self):
        self.assertIn("**Backtest: passed.**", self.text)
        self.assertNotIn("did not validate", self.text)
        recs = section(self.text, "## Recommendation candidates")
        self.assertIn("IV", recs.split("Tier 1 prospects first")[1].split("\n")[0])


class InconclusiveVerdict(unittest.TestCase):
    """2e. An inconclusive verdict states each other check as it stands, not "the other checks hold"."""

    def bt(self, ff, capture):
        tier = {"retained": 21, "customers": 33, "retention_ci": [0.47, 0.78]}
        t3 = {"retained": 83, "customers": 145, "retention_ci": [0.49, 0.65]}
        rows = [dict(tier, tier="Tier 1", win_rate=0.43, records=77, win_rate_ci=None, retention=0.64,
                     fit_failure_rate=0.0, fit_failure_ci=None),
                dict(t3, tier="Tier 3", win_rate=0.44, records=328, win_rate_ci=None, retention=0.57,
                     fit_failure_rate=0.0, fit_failure_ci=None)]
        return {"tiers": rows, "verdict": "inconclusive", "passed": False, "retention_gap": 0.064,
                "beats_shuffled": True, "max_shuffled_retention_gap": 0.01, "fit_failures_fall_with_tier": ff,
                "best_captured_tier12": capture}

    def test_states_each_check(self):
        text = "\n".join(m.interval_lines(self.bt(None, 0.45), m.DEFAULTS))
        self.assertNotIn("other checks hold", text)
        self.assertIn("beats the shuffled outcomes", text)
        self.assertIn("fit failures: not enough data", text)
        self.assertIn("best customers in Tier 1-2: 45%, flagged", text)
        text = "\n".join(m.interval_lines(self.bt(True, 0.8), m.DEFAULTS))
        self.assertIn("fit failures fall by the margin", text)
        self.assertNotIn("flagged", text)


class FitFailuresNobodyRecorded(unittest.TestCase):
    """The fit-failure part is required. With no loss or churn recorded as not a fit it can't be tested, so the
    backtest can't conclude "passed", and 0% in two large tiers is not called a lack of data."""

    def bt(self, ff, recorded, retention=True):
        def tier(name, kept, n):
            return {"tier": name, "customers": n, "retained": kept, "retention": kept / n, "retention_ci": m.wilson(kept, n),
                    "records": 60, "win_rate": 0.4, "win_rate_ci": None, "fit_failure_rate": 0.0, "fit_failure_ci": None}
        rows = [tier("Tier 1", 45, 50), tier("Tier 2", 35, 50), tier("Tier 3", 25, 50)]
        bt = {"tiers": rows, "passed": retention is True and ff is True, "retention_gap": 0.4, "beats_shuffled": True,
              "retention_rises_with_tier": retention, "fit_failures_fall_with_tier": ff, "fit_failure_drop": 0.0,
              "fit_failures_recorded": recorded, "best_captured_tier12": 0.7}
        bt["verdict"] = m.backtest_verdict(bt)
        return bt

    def records(self, kind):
        """80 good customers in one industry, 80 poor ones in another, half of them churned for `kind`."""
        out = []
        for i in range(160):
            good = i < 80
            kept = good or i % 2 == 0
            out.append({"f": {"industry": "A" if good else "B"}, "pos": 1.0 if good else 0.0, "neg": 0.0 if good else 1.0,
                        "kind": "best" if good else "active" if kept else f"churned:{kind}", "won": 1,
                        "retained": 1 if kept else 0})
        return out

    def test_a_required_part_that_cannot_be_tested_is_no_pass(self):
        bt = m.backtest(self.records("partial_fit"), m.DEFAULTS)
        self.assertTrue(bt["retention_rises_with_tier"])
        self.assertEqual(bt["fit_failures_recorded"], 0)
        self.assertFalse(bt["passed"])
        self.assertEqual(bt["verdict"], "inconclusive")
        self.assertEqual(str(bt["fit_failure_drop"]), "0.0")        # never -0

    def test_with_fit_failures_recorded_it_passes_as_before(self):
        bt = m.backtest(self.records("not_fit"), m.DEFAULTS)
        self.assertEqual((bt["passed"], bt["verdict"]), (True, "passed"))

    def test_a_part_under_its_margin_is_no_pass(self):
        self.assertEqual(self.bt(False, 12)["verdict"], "NOT passed")

    def test_the_report_says_what_it_is(self):
        bt = self.bt(None, 0)
        line = m.fit_failure_line(bt, m.DEFAULTS["backtest"])
        self.assertNotIn("not enough data", line)
        self.assertNotIn("-0", line)
        self.assertIn("recorded as not a fit", line)
        text = "\n".join(m.interval_lines(bt, m.DEFAULTS))
        self.assertIn("**Backtest: inconclusive.**", text)
        self.assertIn("40.0 points higher", text)
        self.assertNotIn("can't tell whether the tiers meet the margin", text)
        self.assertIn("recorded as not a fit", m.not_passed_why(bt))
        self.assertNotIn("less than the required margin", m.not_passed_why(bt))

    def test_too_few_customers_for_retention_is_said_beside_the_verdict(self):
        bt = dict(self.bt(None, 0, retention=None), retention_gap=None)
        bt["tiers"][0]["customers"] = 12
        self.assertEqual(bt["verdict"], "NOT passed")
        text = "\n".join(m.interval_lines(bt, m.DEFAULTS))
        self.assertIn("**Backtest: NOT passed.** Retention can't be tested: Tier 1 has 12 customers and Tier 3 has 50, and "
                      "each needs 20.", text)
        self.assertIn("too little data to test", m.not_passed_why(bt))
        self.assertNotIn("no better than shuffled", m.not_passed_why(bt))

    def test_small_tiers_are_still_called_not_enough_data(self):
        bt = dict(self.bt(None, 4), fit_failure_drop=None)
        self.assertIn("not enough data", m.fit_failure_line(bt, m.DEFAULTS["backtest"]))


class Tier1Caveat(unittest.TestCase):
    def test_caveat_follows_its_cause(self):
        cfg = m.DEFAULTS
        self.assertIn("did not validate", m.tier1_caveat({"passed": False, "verdict": "NOT passed"}, False, cfg))
        self.assertIn("inconclusive", m.tier1_caveat({"passed": False, "verdict": "inconclusive"}, True, cfg))
        lowered = m.tier1_caveat({"passed": True, "verdict": "passed"}, True, cfg)
        self.assertNotIn("did not validate", lowered)
        self.assertIn("IV 0.1", lowered)
        self.assertEqual(m.tier1_caveat({"passed": True, "verdict": "passed"}, False, cfg), "")


def reader_leaks(text):
    """What a business reader can't act on: the skill's config keys, command-line flags and its own files."""
    keys = [k for k in m.DEFAULTS if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_])", text)]
    flags = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", text)))
    files = re.findall(r"reason-map\.csv|(?:references|templates|scripts)/[\w.-]+|SKILL\.md|in the config", text)
    return keys + flags + files


@unittest.skipUnless(HAS_SAMPLE, "sample data not generated")
class ReaderFacing(unittest.TestCase):
    """LLM judge (feldspire): the report told the reader to edit `reason-map.csv` and re-run, and to add an
    attribute to `drop_attributes` in the config."""

    def test_sample_report_names_no_skill_files_or_settings(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run(d).returncode, 0)
            text = read(d)
        self.assertIn("Reasons not in the reason map", text)
        self.assertIn("Very strong separators", text)
        self.assertIn("No currency stated", text)
        self.assertEqual(reader_leaks(text), [])

    def test_currency_given_for_the_run(self):
        for extra, cfg in ((("--currency", "EUR"), None), ((), {"currency": "EUR"})):
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "o")   # run() writes the config beside --out, so keep both inside d
                self.assertEqual(run(out, *extra, config=cfg).returncode, 0)
                text = read(out)
            self.assertIn("Amounts are in EUR", text)
            self.assertEqual(reader_leaks(text), [], extra)


if __name__ == "__main__":
    unittest.main()
