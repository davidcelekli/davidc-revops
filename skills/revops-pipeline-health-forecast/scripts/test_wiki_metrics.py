#!/usr/bin/env python3
"""Sales velocity (wiki metrics/sales-velocity.md: qualified opportunities, new business and expansion apart) and
opportunity stage conversion (metrics/opportunity-stage-conversion.md: cohorts by stage entry, by count and value).
Run: python3 -m unittest test_wiki_metrics (from this folder)."""

import csv
import json
import os
import tempfile
import unittest

from test_pipeline_forecast import opp, run_case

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



def closed(i, typ, status, amount=1000, created="2026-03-01", close="2026-04-30", **kw):
    row = opp(i, amount, "Closed Won" if status == "won" else "Closed Lost", created, close, status=status, **kw)
    if typ is not None:
        row["type"] = typ
    return row


def opened(i, typ, stage="Proposal", amount=1000, created="2026-01-15", **kw):
    row = opp(i, amount, stage, created, "2026-12-20", status="open", **kw)
    if typ is not None:
        row["type"] = typ
    return row


def typed_deals(with_type=True):
    t = (lambda x: x) if with_type else (lambda x: None)
    deals = [closed(f"N{i}", t("New Business"), "won" if i < 3 else "lost") for i in range(10)]
    deals += [closed(f"R{i}", t("Renewal"), "won" if i < 9 else "lost") for i in range(10)]
    deals += [opened(f"ON{i}", t("New Business")) for i in range(4)] + [opened(f"OR{i}", t("Renewal")) for i in range(4)]
    return deals


def run(deals, cfg=None, hist=None):
    with tempfile.TemporaryDirectory() as tmp:
        args = ("--as-of", "2026-11-30")
        if cfg:
            p = os.path.join(tmp, "cfg.json")
            with open(p, "w") as fh:
                json.dump(cfg, fh)
            args += ("--config", p)
        rc, s, report, out = run_case(tmp, deals, extra={"--stage-history": hist} if hist else None, args=args)
        rows = []
        if rc == 0 and hist:
            with open(os.path.join(tmp, "out", "stage_conversion.csv")) as fh:
                rows = list(csv.DictReader(fh))
    assert rc == 0, out
    return s, report, {r["stage"]: r for r in rows}


class VelocityByDealType(unittest.TestCase):
    """Renewals win more often, so one blended win rate overstates new-business velocity."""

    def test_each_type_has_its_own_inputs(self):
        self.assertIn("deal_type", wiki_spec(self, "sales-velocity")["splits"])
        s, report, _ = run(typed_deals())
        self.assertEqual([v["deal_type"] for v in s["velocity"]], ["all"])     # by segment only, as before
        rows = {v["deal_type"]: v for v in s["velocity"] + s["velocity_by_type"]}
        self.assertEqual(set(rows), {"all", "new business", "renewal"})
        nb, rn, al = rows["new business"], rows["renewal"], rows["all"]
        self.assertEqual((nb["win_rate"], nb["closed_n"], nb["qualified_open_deals"]), (0.3, 10, 4))
        self.assertEqual((rn["win_rate"], rn["closed_n"]), (0.9, 10))
        self.assertAlmostEqual(nb["velocity_per_day"], 4 * 1000 * 0.3 / 60)
        self.assertAlmostEqual(rn["velocity_per_day"], 4 * 1000 * 0.9 / 60)
        self.assertTrue(al["blended"])
        self.assertAlmostEqual(al["win_rate"], 0.6)
        self.assertIn("| all | new business |", report)
        self.assertIn("all types together", report)

    def test_no_type_column_keeps_the_old_numbers(self):
        s, report, _ = run(typed_deals(with_type=False))
        self.assertEqual([v["deal_type"] for v in s["velocity"]], ["all"])
        self.assertEqual(s["velocity_by_type"], [])
        v = s["velocity"][0]
        self.assertFalse(v["blended"])
        self.assertEqual((v["open_deals"], v["qualified_open_deals"]), (8, 8))
        self.assertAlmostEqual(v["velocity_per_day"], 8 * 1000 * 0.6 / 60)   # the same as before the change


ORDER = (("Discovery", "2026-02-01"), ("Qualified", "2026-02-15"), ("Proposal", "2026-03-01"))


def path(i, n, names=None):
    names = names or [s for s, _ in ORDER]
    return [{"opportunity_id": i, "stage": names[k], "entered_date": ORDER[k][1]} for k in range(n)]


def qualified_case(names=None):
    names = names or [s for s, _ in ORDER]
    deals, hist = [], []
    for i in range(10):
        deals.append(closed(f"C{i}", None, "won" if i < 5 else "lost"))
        hist += path(f"C{i}", 3, names)
    for i, st in enumerate([names[0]] * 3 + [names[1]] + [names[2]] * 2):
        deals.append(opened(f"O{i}", None, stage=st))
        hist += path(f"O{i}", names.index(st) + 1, names)
    return deals, hist


class VelocityCountsQualifiedDeals(unittest.TestCase):
    def test_a_stage_named_qualified_is_the_default_cut(self):
        self.assertIn("unqualified_opportunities", wiki_spec(self, "sales-velocity")["excludes"])
        deals, hist = qualified_case()
        s, report, _ = run(deals, hist=hist)
        v = s["velocity"][0]
        self.assertEqual((v["open_deals"], v["qualified_open_deals"]), (6, 3))
        self.assertAlmostEqual(v["velocity_per_day"], 3 * 1000 * 0.5 / 60)
        b = s["velocity_basis"]
        self.assertEqual((b["qualified_stage"], b["source"], b["open_not_qualified"]), ("Qualified", "stage name", 3))
        self.assertIn("at Qualified or later", report)

    def test_the_setting_moves_the_cut(self):
        deals, hist = qualified_case()
        s, _, _ = run(deals, cfg={"qualified_stage": "Proposal"}, hist=hist)
        self.assertEqual(s["velocity"][0]["qualified_open_deals"], 2)
        self.assertEqual(s["velocity_basis"]["source"], "setting")

    def test_the_acceptance_stage_stands_in(self):
        deals, hist = qualified_case()
        s, _, _ = run(deals, cfg={"acceptance_stage": "Proposal"}, hist=hist)
        self.assertEqual((s["velocity"][0]["qualified_open_deals"], s["velocity_basis"]["source"]), (2, "acceptance stage"))

    def test_without_a_qualification_stage_every_open_deal_counts_and_the_report_says_so(self):
        deals, hist = qualified_case(["Stage A", "Stage B", "Stage C"])
        s, report, _ = run(deals, hist=hist)
        v = s["velocity"][0]
        self.assertEqual((v["open_deals"], v["qualified_open_deals"]), (6, 6))
        self.assertEqual((s["velocity_basis"]["qualified_stage"], s["velocity_basis"]["open_counted"]), (None, "all open"))
        self.assertIn("every open deal counts, qualified or not", report)
        self.assertTrue(any(x.startswith("Velocity from qualified deals") for x in s["not_assessed"]))


class VelocityNeedsAKnownStageOrder(unittest.TestCase):
    def test_file_order_is_no_cut(self):
        # no stage history: the order is the open stages' file order, which lists Negotiation before Qualified
        deals = [closed(f"C{i}", None, "won" if i < 5 else "lost") for i in range(10)]
        deals += [opened("O1", None, stage="Negotiation"), opened("O2", None, stage="Qualified"),
                  opened("O3", None, stage="Discovery")]
        s, report, _ = run(deals)
        self.assertEqual((s["velocity"][0]["qualified_open_deals"], s["velocity_basis"]["qualified_stage"]), (3, None))
        self.assertFalse(s["velocity_basis"]["order_known"])
        self.assertIn("the stage order is unknown", report)


def entry(i, stages):
    return [{"opportunity_id": i, "stage": st, "entered_date": day} for st, day in stages]


class StageConversionByEntryCohort(unittest.TestCase):
    """Deals that entered a stage in the 4 history quarters, followed to today, open ones included."""

    def case(self):
        deals, hist = [], []
        for i in range(4):     # entered A in the window, won through C, big deals
            deals.append(closed(f"W{i}", None, "won", 1000, "2026-02-01", "2026-05-01"))
            hist += entry(f"W{i}", [("A", "2026-02-01"), ("B", "2026-03-01"), ("C", "2026-04-01")])
        for i in range(4):     # entered A in the window, lost there, small deals
            deals.append(closed(f"L{i}", None, "lost", 100, "2026-02-01", "2026-04-01"))
            hist += entry(f"L{i}", [("A", "2026-02-01")])
        for i in range(2):     # entered A in the window, now open at B
            deals.append(opened(f"O{i}", None, "B", 500))
            hist += entry(f"O{i}", [("A", "2026-03-01"), ("B", "2026-04-01")])
        for i in range(2):     # entered A in the window, lost after it: the close-date cohort misses them
            deals.append(closed(f"Q{i}", None, "lost", 100, "2026-03-01", "2026-10-15"))
            hist += entry(f"Q{i}", [("A", "2026-03-01")])
        for i in range(3):     # decoy: entered A after the window
            deals.append(opened(f"N{i}", None, "A", 100, "2026-10-05"))
            hist += entry(f"N{i}", [("A", "2026-10-05")])
        for i in range(2):     # decoy: entered A before the window, closed in it: close-date cohort only
            deals.append(closed(f"E{i}", None, "lost", 100, "2025-08-01", "2025-11-01"))
            hist += entry(f"E{i}", [("A", "2025-08-01")])
        return deals, hist

    def test_cohort_by_entry_with_value(self):
        deals, hist = self.case()
        s, report, rows = run(deals, hist=hist)
        a, b = rows["A"], rows["B"]
        self.assertEqual((a["cohort_entered"], a["cohort_advanced"], a["cohort_open"]), ("12", "6", "0"))
        self.assertAlmostEqual(float(a["cohort_conversion"]), 0.5)
        self.assertAlmostEqual(float(a["cohort_conversion_value"]), 5000 / 5600, places=3)
        self.assertEqual((b["cohort_entered"], b["cohort_advanced"], b["cohort_open"]), ("6", "4", "2"))
        self.assertEqual(b["cohort_maturing"], "True")
        self.assertEqual(a["cohort_maturing"], "False")
        js = {r["stage"]: r for r in s["stage_cohorts"]["rows"]}
        self.assertEqual(js["A"]["entered"], 12)
        self.assertEqual(s["stage_cohorts"]["from"], "2025-10-01")
        self.assertIn("Conversion by entry cohort", report)
        self.assertIn("by value", report)

    def test_close_date_view_is_unchanged(self):
        deals, hist = self.case()
        _, _, rows = run(deals, hist=hist)
        # closed in the window with history: W x4, L x4, E x2; advanced from A: the 4 W
        self.assertEqual(rows["A"]["reached"], "10")
        self.assertAlmostEqual(float(rows["A"]["conversion_to_next"]), 0.4)


if __name__ == "__main__":
    unittest.main()
