#!/usr/bin/env python3
"""Metrics computed as the RevOps wiki defines them: NRR and GRR on a trailing 12-month cohort (headline) next to the
quarterly series, commitment burn against the current year's grant, and renewal-opportunity lead time as a median and
a share under the threshold, with the worked lead time from first activity (stdlib only)."""

import contextlib
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import renewals as rn  # noqa: E402

# The wiki's machine-readable definition of each metric (generated from its Metric page). The
# behaviour tests below also check the wiki still says what this skill does, so changing either
# side alone fails a test.
_WIKI_METRICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                             "revops-complete-audit", "references", "wiki", "metrics.json")


def wiki_spec(case, slug):
    if not os.path.exists(_WIKI_METRICS):
        case.skipTest("the wiki is not installed next to this skill")
    with open(_WIKI_METRICS, encoding="utf-8") as fh:
        import json as _json
        return next(m["spec"] for m in _json.load(fh)["metrics"] if m["slug"] == slug)


ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SAMPLE = os.path.join(ROOT, "sample-data", "renewals")
MH = ["account", "month", "starting", "new", "expansion", "contraction", "churn"]
# D and E hold ARR on 2025-01-01; J joins in March (the decoy: it is outside the 12-month cohort)
YEAR = [["D", "2025-01", "2000", "0", "0", "0", "0"],
        ["E", "2025-01", "1000", "0", "0", "0", "0"],
        ["J", "2025-03", "", "3000", "0", "0", "0"],
        ["E", "2025-04", "", "0", "0", "0", "1000"],
        ["D", "2025-06", "", "0", "500", "0", "0"],
        ["J", "2025-08", "", "0", "0", "1000", "0"],
        ["D", "2025-09", "", "0", "0", "200", "0"],
        ["D", "2025-12", "", "0", "0", "0", "0"]]


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return path


def run(args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = rn.main(list(args))
    return code, buf.getvalue()


class Tmp(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def read(self, name):
        with open(os.path.join(self.d, "o", name), encoding="utf-8") as fh:
            return json.load(fh) if name.endswith(".json") else fh.read()

    def rows(self, name):
        with open(os.path.join(self.d, "o", name), newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))


class TrailingTwelveMonths(Tmp):
    def ret(self, rows):
        return rn.retention(rn.load_movements(write_csv(os.path.join(self.d, "m.csv"), MH, rows))[0], rn.config())

    def test_cohort_of_accounts_paying_twelve_months_earlier(self):
        for slug in ("net-revenue-retention", "gross-revenue-retention"):
            spec = wiki_spec(self, slug)
            self.assertEqual((spec["window"], spec["cohort"]), ("trailing_12m", "start_of_window"), slug)
            self.assertIn("new_customers_in_period", spec["excludes"], slug)
        out = self.ret(YEAR)
        t = [r for r in out["rows"] if r["grain"] == "trailing_12m"]
        self.assertEqual([r["period"] for r in t], ["2025-Q4"])     # only one quarter end has 12 months behind it
        t = t[0]
        self.assertEqual((t["window"], t["window_start"], t["window_end"]),
                         ("trailing 12 months", "2025-01-01", "2025-12-31"))
        # start 3000 (D 2000 + E 1000); +500 expansion, -200 contraction, -1000 churn; J's movements are left out
        self.assertEqual((t["start"], t["logos_start"], t["nrr_pct"], t["grr_pct"]), (3000.0, 2, 76.7, 60.0))
        self.assertEqual(t["logos_churned"], 1)

    def test_quarterly_rows_are_unchanged_and_labelled(self):
        out = self.ret(YEAR)
        q4 = next(r for r in out["rows"] if r["grain"] == "quarter" and r["period"] == "2025-Q4")
        self.assertEqual(q4["window"], "quarter")
        self.assertEqual((q4["start"], q4["nrr_pct"], q4["grr_pct"]), (4300.0, 100.0, 100.0))
        self.assertEqual({r["window"] for r in out["rows"] if r["grain"] == "month"}, {"month"})
        self.assertEqual({r["window"] for r in out["rows"] if r["grain"] == "cohort"}, {"since cohort start"})

    def test_cli_headline_is_the_twelve_month_figure_named_nrr(self):
        c = write_csv(os.path.join(self.d, "c.csv"), ["account", "contract_id", "start", "renewal_date", "annual_value",
                                                      "currency"],
                      [["D", "C1", "2024-06-01", "2027-06-01", "2300", "USD"]])
        m = write_csv(os.path.join(self.d, "m.csv"), MH, YEAR)
        code, out = run(["--contracts", c, "--arr-movements", m, "--as-of", "2026-01-15", "--out",
                         os.path.join(self.d, "o")])
        self.assertEqual(code, 0, out)
        ret = self.read("renewals_summary.json")["retention"]
        h = ret["headline"]
        self.assertEqual((h["window"], h["period"], h["nrr_pct"], h["grr_pct"]),
                         ("trailing 12 months", "2025-Q4", 76.7, 60.0))
        self.assertEqual(list(ret)[0], "headline")
        self.assertEqual(ret["trailing_12m"]["nrr_pct"], 76.7)
        self.assertEqual(ret["latest_quarter"]["nrr_pct"], 100.0)            # kept for older readers
        self.assertEqual(ret["quarterly"][-1]["window"], "quarter")
        text = self.read("report.md")
        sec = text[text.index("## Retention"):]
        self.assertIn("NRR 76.7%", sec)
        self.assertIn("GRR 60.0%", sec)
        self.assertLess(sec.index("NRR 76.7%"), sec.index("Quarterly NRR"))
        self.assertIn("wiki's net revenue retention and gross revenue retention pages", sec)
        self.assertTrue(ret["headline"]["sources"]["nrr"].endswith("metrics/net-revenue-retention.md"))
        self.assertTrue(ret["headline"]["sources"]["grr"].endswith("metrics/gross-revenue-retention.md"))
        rc = [r for r in self.rows("retention.csv") if r["grain"] == "trailing_12m"]
        self.assertEqual([(r["window"], r["nrr_pct"]) for r in rc], [("trailing 12 months", "76.7")])

    def test_short_history_has_no_headline_and_never_promotes_the_quarter(self):
        c = write_csv(os.path.join(self.d, "c.csv"), ["account", "contract_id", "start", "renewal_date", "annual_value",
                                                      "currency"],
                      [["D", "C1", "2024-06-01", "2027-06-01", "2300", "USD"]])
        m = write_csv(os.path.join(self.d, "m.csv"), MH, [r for r in YEAR if r[1] <= "2025-09"])
        code, out = run(["--contracts", c, "--arr-movements", m, "--as-of", "2025-10-15", "--out",
                         os.path.join(self.d, "o")])
        self.assertEqual(code, 0, out)
        h = self.read("renewals_summary.json")["retention"]["headline"]
        self.assertIsNone(h["nrr_pct"])
        self.assertIsNone(h["grr_pct"])
        self.assertTrue(h["status"].startswith("not assessed"), h["status"])
        sec = self.read("report.md")
        sec = sec[sec.index("## Retention"):]
        self.assertIn("NRR and GRR: not assessed", sec)
        self.assertIn("Quarterly NRR", sec)

    @unittest.skipUnless(os.path.isdir(SAMPLE), "sample data not alongside")
    def test_sample_trailing_row_matches_the_opening_cohort_after_four_quarters(self):
        out = rn.retention(rn.load_movements(os.path.join(SAMPLE, "arr_movements.csv"))[0], rn.config())
        t = next(r for r in out["rows"] if r["grain"] == "trailing_12m" and r["period"] == "2025-Q4")
        c = next(r for r in out["rows"] if r["grain"] == "cohort" and r["period"] == "2025-Q4"
                 and r["cohort"].startswith("before"))
        self.assertEqual((t["nrr_pct"], t["grr_pct"]), (c["nrr_pct"], c["grr_pct"]))
        self.assertEqual((t["nrr_pct"], t["grr_pct"]), (93.6, 88.1))


HB = ["account", "contract_id", "start", "renewal_date", "auto_renew", "commitment", "annual_value", "currency"]


class AnnualGrants(Tmp):
    """commitment-burn-rate: where credit is granted a year at a time on a multi-year deal, measure against the
    current year's grant (as revops-billing-collections does); with no commitment period, the whole term."""

    def burn(self, period_col=True, period="annual"):
        head = HB + (["commitment_period"] if period_col else [])
        row = ["Multi", "M1", "2025-04-01", "2028-04-01", "no", "120000", "120000", "USD"] + ([period] if period_col else [])
        cs, _ = rn.load_contracts(write_csv(os.path.join(self.d, "c.csv"), head, [row]), {})
        cal = rn.calendar(cs, rn.dt.date(2026, 12, 1), rn.config())
        usage = [["Multi", f"{y}-{m:02d}", "10000"] for y, m in ([(2025, x) for x in range(4, 13)] +
                                                                [(2026, x) for x in range(1, 4)])]
        usage += [["Multi", f"2026-{m:02d}", "12000"] for m in range(4, 12)]
        u, _ = rn.load_usage(write_csv(os.path.join(self.d, "u.csv"), ["account", "month", "consumed"], usage))
        return rn.usage_burn(cal, u, rn.dt.date(2026, 12, 1), rn.config())["rows"][0]

    def test_annual_grant_is_measured_against_the_current_contract_year(self):
        r = self.burn()
        self.assertEqual((r["commitment_period"], r["period_start"], r["period_end"]),
                         ("annual", "2026-04-01", "2027-03-31"))
        self.assertEqual((r["consumed"], r["consumed_pct"], r["term_elapsed_pct"]), (96000.0, 80.0, 66.8))
        self.assertEqual(r["burn_ratio"], 1.2)
        self.assertEqual(r["projected_run_out"], "2027-01-30")
        self.assertEqual(r["flag"], "Early renewal")
        self.assertIn("grant year", r["what"])

    def test_without_a_period_the_whole_term_rule_stays_and_says_so(self):
        for has_col in (False, True):
            with self.subTest(column=has_col):
                r = self.burn(period_col=has_col, period="")
                self.assertEqual(r["consumed"], 216000.0)     # every month since the start, against the whole term
                self.assertEqual(r["flag"], "Commitment used up")
                self.assertEqual((r["period_start"], r["period_end"]), ("2025-04-01", "2028-03-31"))
                self.assertIn("whole term", r["commitment_period"])

    def test_monthly_and_unreadable_periods_are_not_assessed(self):
        self.assertIn("monthly minimum", self.burn(period="monthly")["flag"])
        r = self.burn(period="fortnightly")
        self.assertTrue(r["flag"].startswith("not assessed"), r["flag"])
        self.assertIn("fortnightly", r["flag"])

    def test_usage_starting_inside_the_grant_year_is_not_assessed(self):
        # as revops-billing-collections: a grant year the usage file does not cover from its start can't be burned
        head = HB + ["commitment_period"]
        cs, _ = rn.load_contracts(write_csv(os.path.join(self.d, "c.csv"), head, [
            ["Multi", "M1", "2025-04-01", "2028-04-01", "no", "120000", "120000", "USD", "annual"]]), {})
        cal = rn.calendar(cs, rn.dt.date(2026, 12, 1), rn.config())
        usage = [["Multi", f"2026-{m:02d}", "12000"] for m in range(6, 12)]
        u, _ = rn.load_usage(write_csv(os.path.join(self.d, "u.csv"), ["account", "month", "consumed"], usage))
        r = rn.usage_burn(cal, u, rn.dt.date(2026, 12, 1), rn.config())["rows"][0]
        self.assertTrue(r["flag"].startswith("not assessed: the usage file does not cover"), r["flag"])
        self.assertIn("2026-04", r["flag"])

    def test_burn_history_follows_the_same_grant(self):
        head = HB + ["commitment_period"]
        cs, _ = rn.load_contracts(write_csv(os.path.join(self.d, "c.csv"), head, [
            ["Multi", "M1", "2025-04-01", "2028-04-01", "no", "120000", "120000", "USD", "annual"]]), {})
        cal = rn.calendar(cs, rn.dt.date(2026, 12, 1), rn.config())
        usage = [["Multi", f"2026-{m:02d}", "12000"] for m in range(4, 12)]
        u, _ = rn.load_usage(write_csv(os.path.join(self.d, "u.csv"), ["account", "month", "consumed"], usage))
        hist = dict(rn.burn_history(cal, u)["multi"])
        self.assertAlmostEqual(hist[rn.dt.date(2026, 11, 30)], round(0.8 / (244 / 365), 3))


class LeadTime(Tmp):
    CON = ["account", "contract_id", "start", "renewal_date", "annual_value", "currency", "owner"]
    OPP = ["opportunity_id", "account", "contract_id", "type", "stage", "created_date", "close_date", "segment"]

    def go(self, opps, extra_col=None, cfg=None):
        cons = [["Oak", "C1", "2026-03-01", "2027-03-01", "1000", "USD", "Ana"],
                ["Elm", "C2", "2026-02-01", "2027-02-01", "1000", "USD", "Ana"],
                ["Fir", "C3", "2026-04-01", "2027-04-01", "1000", "USD", "Bo"],
                ["Ash", "C4", "2026-01-15", "2027-01-15", "1000", "USD", "Bo"]]
        head = self.OPP + ([extra_col] if extra_col else [])
        args = ["--contracts", write_csv(os.path.join(self.d, "c.csv"), self.CON, cons),
                "--opportunities", write_csv(os.path.join(self.d, "o.csv"), head, opps),
                "--as-of", "2026-12-01", "--out", os.path.join(self.d, "o")]
        if cfg:
            with open(os.path.join(self.d, "cfg.json"), "w") as fh:
                json.dump(cfg, fh)
            args += ["--config", os.path.join(self.d, "cfg.json")]
        code, out = run(args)
        self.assertEqual(code, 0, out)
        return self.read("renewals_summary.json")["opportunities"]

    OPPS = [["O1", "Oak", "C1", "Renewal", "Open", "2026-11-01", "2027-03-01", "Mid"],     # 120 days: on time
            ["O2", "Elm", "C2", "Renewal", "Open", "2026-10-06", "2027-02-01", "Mid"],     # 118 days: late
            ["O3", "Fir", "C3", "Renewal", "Open", "2026-08-01", "2027-04-01", "Ent"]]     # 243 days

    def test_median_and_share_under_the_threshold(self):
        spec = wiki_spec(self, "renewal-opportunity-lead-time")
        self.assertEqual(spec["stats"], ["median", "share_under_target"])
        s = self.go(self.OPPS)
        lt = s["renewal_lead_time"]
        self.assertEqual((lt["threshold_days"], lt["n"], lt["median_days"]), (120, 3, 120))
        self.assertEqual((lt["under_threshold"]["x"], lt["under_threshold"]["n"]), (1, 3))
        self.assertEqual(lt["no_opportunity"], 1)                      # C4 has none: counted apart
        self.assertEqual(s["renewal_late"], ["C2"])                    # per-row flags as before
        self.assertEqual(lt["by_owner"]["Ana"]["median_days"], 119)
        self.assertEqual(lt["by_segment"]["Ent"]["n"], 1)
        self.assertTrue(lt["worked"]["status"].startswith("not assessed"))
        text = self.read("report.md")
        self.assertIn("Median lead time 120 days", text)

    def test_threshold_is_configurable(self):
        s = self.go(self.OPPS, cfg={"renewal_opp_lead_days": 100})
        self.assertEqual(s["renewal_lead_time"]["threshold_days"], 100)
        self.assertEqual(s["renewal_lead_time"]["under_threshold"]["x"], 0)
        self.assertEqual(s["renewal_late"], [])
        self.assertEqual(s["renewal_lead_days"], 100)

    def test_bad_threshold_is_refused(self):
        self.assertIn("renewal_opp_lead_days", rn.check_config(rn.config({"renewal_opp_lead_days": -1})))

    def test_worked_lead_time_from_first_activity(self):
        opps = [o + [a] for o, a in zip(self.OPPS, ["2027-01-15", "", "2026-09-01"])]
        s = self.go(opps, extra_col="first_activity_date")
        w = s["renewal_lead_time"]["worked"]
        self.assertEqual((w["status"], w["n"], w["median_days"]), ("assessed", 2, 128.5))
        self.assertEqual((w["under_threshold"]["x"], w["under_threshold"]["n"]), (1, 2))
        r = {x["contract_id"]: x for x in self.rows("renewal_opportunities.csv")}
        self.assertEqual((r["C1"]["first_activity_date"], r["C1"]["worked_lead_days"]), ("2027-01-15", "45"))
        self.assertEqual(r["C2"]["worked_lead_days"], "")
        self.assertEqual(r["C1"]["flag"], "On time")                   # the flag still reads the created date


if __name__ == "__main__":
    unittest.main()
