#!/usr/bin/env python3
"""Wiki conformance: every default either equals the value on the wiki page it cites or is labelled a pack default
or a setting, in the script and in references/method.md. Run: python3 -m unittest test_wiki_defaults.py"""

import os
import re
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import marketing_performance as mp  # noqa: E402

METHOD = os.path.join(HERE, "..", "references", "method.md")

# key -> (value the wiki states, wiki page that states it)
WIKI = {
    "period_months": (12, "metrics/marketing-spend-ratio.md: 'a trailing twelve months'"),
    "mql_acceptance_target": (0.70, "metrics/mql-acceptance-rate.md: 'roughly 70% or more' (operator), 70-90% (Pedowitz)"),
    "mql_decision_hours": (24, "metrics/mql-acceptance-rate.md: 'decision window at 24 hours' (Pedowitz)"),
    "rejection_trigger": (0.30, "metrics/mql-acceptance-rate.md: 'Rejection above 30%' (Rework, a placeholder)"),
    "rejection_trigger_months": (2, "metrics/mql-acceptance-rate.md: 'for two months running' (Rework)"),
    "sal_to_opp_floor": (0.5, "areas/marketing.md: 'well under half of accepted leads' (operator)"),
    "accepted_to_opp_window_days": (90, "metrics/lead-stage-conversion-rate.md: 'within a stated window (for example 90 days)'"),
    "cac_lag_months": (3, "metrics/cac-payback-period.md: 'a quarter, with S&M lagged one period'"),
    "payback_targets": ({"smb": 12, "mid-market": 18, "enterprise": 24}, "metrics/cac-payback-period.md: Bessemer targets"),
    "free_to_paid_months": (6, "areas/marketing.md: 'free-to-paid within six months' (Growth Unhinged 2026)"),
}
PACK = {"fiscal_year_start_month", "utc_offset_hours", "currency", "marketing_sources", "set_at_creation_grace_days",
        "influence_lookback_days", "influence_channels", "min_closed_to_rank", "small_sample", "segment_untagged_max", "ltv_match_min",
        "pqa_window_days", "ltv_min_churned"}
SETTINGS = {"date_order", "fx", "sourced_by_map", "channel_map", "gross_margin", "spend_includes_sbc", "entry_model", "motion", "stage"}


def method_rows():
    with open(METHOD, encoding="utf-8") as fh:
        text = fh.read()
    return {m.group(1): m.group(2) for m in re.finditer(r"^\| `(\w+)` \| [^|]* \| ([^|]*) \|", text, re.M)}


class Defaults(unittest.TestCase):
    def test_every_default_is_classified(self):
        self.assertEqual(set(mp.DEFAULTS), set(WIKI) | PACK | SETTINGS)
        self.assertFalse(set(WIKI) & PACK or set(WIKI) & SETTINGS or PACK & SETTINGS)

    def test_wiki_backed_defaults_equal_the_wiki(self):
        for k, (value, page) in WIKI.items():
            with self.subTest(key=k, page=page):
                self.assertEqual(mp.DEFAULTS[k], value)

    def test_method_labels_every_key(self):
        rows = method_rows()
        for k in mp.DEFAULTS:
            with self.subTest(key=k):
                self.assertIn(k, rows, "missing from the method.md defaults table")
                label = rows[k]
                if k in PACK:
                    self.assertIn("[pack default]", label)
                elif k in SETTINGS:
                    self.assertIn("[setting]", label)
                else:
                    self.assertNotIn("pack default", label)
                    self.assertRegex(label, r"\[(wiki|operator|vendor|practitioner|survey)")

    def test_script_comments_label_pack_defaults(self):
        with open(os.path.join(HERE, "marketing_performance.py"), encoding="utf-8") as fh:
            src = fh.read()
        block = src[src.index("DEFAULTS = {"):src.index("STANDARD_NAMES")]
        for k in PACK:
            with self.subTest(key=k):
                line = next(l for l in block.splitlines() if l.strip().startswith(f'"{k}"'))
                self.assertIn("[pack default]", line)

    def test_numbers_the_wiki_rejects_are_not_thresholds(self):
        flat = repr(mp.DEFAULTS)
        for bad in ("0.13", "0.15", "6.0"):   # 13% MQL-to-SQL, 15-30% PQL, Aleph's 'top quartile 6 months'
            self.assertNotIn(bad, flat)


if __name__ == "__main__":
    unittest.main()
