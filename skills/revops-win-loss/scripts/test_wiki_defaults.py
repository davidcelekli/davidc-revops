#!/usr/bin/env python3
"""Wiki conformance: every default either equals the value on the wiki page it cites, is shared with
revops-pipeline-health-forecast (and equals its value), or is labelled a pack default or a setting, in the script and in
references/method.md. Run: python3 -B -m unittest test_wiki_defaults.py"""

import importlib.util
import os
import re
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import win_loss as wl  # noqa: E402

METHOD = os.path.join(HERE, "..", "references", "method.md")
FORECAST = os.path.join(HERE, "..", "..", "revops-pipeline-health-forecast", "scripts", "pipeline_forecast.py")

# key -> (value the wiki states, wiki page that states it)
WIKI = {
    "report_min_closed": (100, "metrics/competitive-win-rate.md: 'at least 100 closed deals' (Gong)"),
    "interview_min": (25, "metrics/loss-reason-quality.md: '25-30 interviews per segment' (Clozd)"),
    "battlecard_recent_quarters": (2, "failure-modes/stale-playbooks-and-battlecards.md: 'the last two quarters'"),
    "outcome_categories": (["Competitor", "Went dark"],
                           "metrics/loss-reason-quality.md: outcomes such as 'chose a competitor' or 'went dark'"),
}
SHARED = {"fiscal_year_start_month", "history_quarters", "win_rate_basis", "small_sample_n", "alpha",
          "lost_stage_words", "excluded_stage_words", "unqualified_stage_words", "acceptance_stage", "stage_order",
          "pricing_model"}
PACK = {"catch_all_flag", "outcome_flag", "concentration_flag", "detail_missing_flag", "stage_fit",
        "stage_mismatch_flag", "catch_all_categories", "min_quality_losses", "competitor_min_n",
        "competitor_fill_ratio", "fill_min_n", "no_competitor_words", "unnamed_competitor_words", "trend_min_losses",
        "shift_min_points", "win_reason_missing_flag", "battlecard_max_age_days", "battlecard_drop_points",
        "battlecard_min_deals", "tenure_bands_months", "truth_rate_flag", "truth_min_n", "revival_after_months",
        "revival_on_change", "revival_exclude", "revival_max_months", "revival_min_deals", "job_change_min_days",
        "job_change_max_days"}
SETTINGS = {"detail_required_above", "date_order", "reason_map", "enablement_people"}


def method_rows():
    with open(METHOD, encoding="utf-8") as fh:
        text = fh.read()
    return {m.group(1): m.group(2) for m in re.finditer(r"^\| `(\w+)` \| [^|]* \| ([^|]*) \|", text, re.M)}


class Defaults(unittest.TestCase):
    def test_every_default_is_classified(self):
        self.assertEqual(set(wl.DEFAULTS), set(WIKI) | SHARED | PACK | SETTINGS)
        groups = [set(WIKI), SHARED, PACK, SETTINGS]
        for i, a in enumerate(groups):
            for b in groups[i + 1:]:
                self.assertFalse(a & b)

    def test_wiki_backed_defaults_equal_the_wiki(self):
        self.assertEqual(wl.DETAIL_LINE_USD, 25000)      # sources/gitlab-handbook-gtm-stages.md: written detail above $25,000
        for k, (value, page) in WIKI.items():
            with self.subTest(key=k, page=page):
                self.assertEqual(wl.DEFAULTS[k], value)

    @unittest.skipUnless(os.path.isfile(FORECAST), "revops-pipeline-health-forecast not alongside")
    def test_shared_defaults_equal_pipeline_forecast(self):
        spec = importlib.util.spec_from_file_location("pipeline_forecast_for_test", FORECAST)
        pf = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pf)
        for k in SHARED:
            with self.subTest(key=k):
                self.assertEqual(wl.DEFAULTS[k], pf.DEFAULT_CONFIG[k])
        for name in ("WON", "NO_DECISION"):
            self.assertEqual(getattr(wl, name).pattern, getattr(pf, name).pattern)
        self.assertEqual(wl.CORE_LOST, pf.CORE_LOST)
        for field, names in wl.ALIASES["opportunities"].items():
            if field in pf.ALIASES:
                with self.subTest(field=field):
                    self.assertEqual(names, pf.ALIASES[field])

    @unittest.skipUnless(os.path.isfile(FORECAST), "revops-pipeline-health-forecast not alongside")
    def test_parsers_and_statuses_behave_like_pipeline_forecast(self):
        spec = importlib.util.spec_from_file_location("pipeline_forecast_for_test", FORECAST)
        pf = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pf)
        cfg = wl.config()
        words = ["", "Won", "won", "Closed Won", "Not won", "Won't pursue", "Won\u2019t pursue", "Lost", "Closed Lost",
                 "Closed", "closed", "No decision", "No-Decision", "no_decision", "Dead", "Cancelled", "Abandoned",
                 "Open", "Active", "Pipeline", "In progress", "Duplicate", "Junk", "Spam", "Invalid", "Unqualified",
                 "Disqualified", "Unqualified - no budget", "Duplicate of OPP-1", "Proposal", "Stage 3", "Pending"]
        reasons = ["", "Price", "No decision", "Junk lead", "Unqualified - no budget", "Duplicate record", "Spam"]
        for status in words:
            for stage in words:
                for reason in reasons:
                    with self.subTest(status=status, stage=stage, reason=reason):
                        self.assertEqual(wl.norm_status(status, stage, reason, cfg),
                                         pf.norm_status(status, stage, reason, pf.DEFAULT_CONFIG))
                        self.assertEqual(wl.deal_exclusion(status, stage, reason, cfg),
                                         pf.deal_exclusion(status, stage, reason, pf.DEFAULT_CONFIG))
        for v in ("2026-03-31", "2026-03-31T23:30:00-08:00", "03/04/2026", "31/03/2026", "Mar 10, 2026",
                  "10 March 2026", "2026/03/10", "13-Mar-26", "2026-02-30", "garbage", "", "3/4/26"):
            for day_first in (False, True):
                with self.subTest(date=v, day_first=day_first):
                    self.assertEqual(wl.to_date(v, day_first), pf.to_date(v, day_first))
        for v in ("$12,500.00", "(1,000)", "EUR 300", "300 EUR", "A$5,000", "ZZ$5", "1.234,50", "12k", "€1,200",
                  "-45", "+7.5", "12%", "", "abc", "US$ 99"):
            with self.subTest(amount=v):
                self.assertEqual(wl.to_num(v), pf.to_num(v))
                self.assertEqual(wl.cell_currency(v), pf.cell_currency(v))
        rows = [{"created": "03/04/2026", "close_date": "05/06/2026", "last_activity": "20/06/2026"}]
        self.assertEqual(wl.detect_date_order([rows[0][f] for f in wl.OPP_DATES if rows[0].get(f)]),
                         pf.detect_date_order([rows[0][f] for f in pf.OPP_DATES if rows[0].get(f)]))
        self.assertEqual(wl.OPP_DATES, pf.OPP_DATES)
        for day in ("2026-01-15", "2026-02-01", "2026-11-03", "2027-01-31"):
            for fy in (1, 2, 7, 12):
                with self.subTest(day=day, fy=fy):
                    d = wl.dt.date.fromisoformat(day)
                    self.assertEqual(wl.fiscal_quarter(d, fy), pf.fiscal_quarter(d, fy))

    def test_method_labels_every_key(self):
        rows = method_rows()
        for k in wl.DEFAULTS:
            with self.subTest(key=k):
                self.assertIn(k, rows, "missing from the method.md defaults table")
                label = rows[k]
                if k in PACK:
                    self.assertIn("[pack default]", label)
                elif k in SETTINGS:
                    self.assertIn("[setting]", label)
                elif k in SHARED:
                    self.assertIn("[shared]", label) if "[setting]" not in label else None
                    self.assertTrue("[shared]" in label or "shared" in label)
                else:
                    self.assertIn("[wiki]", label)


if __name__ == "__main__":
    unittest.main()
