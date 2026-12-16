#!/usr/bin/env python3
"""Third review: a tile or sentence with no figure behind it is left out, never 0; charts whose dates can't tell their
order follow the dashboard's other files. Run: python3 -m unittest test_review5 (from this folder)."""

import csv
import json
import os
import shutil
import tempfile
import unittest

import build_dashboard as bd
import tables
from test_newer_presets import SKILLS_ROOT
from test_presets import EXAMPLES, Base, have, load, save


class Tiles(Base):
    def edited(self, kind, src, name, edit, drop=()):
        folder = os.path.join(self.dir, "src_" + kind)
        shutil.copytree(src, folder)
        for x in drop:
            os.path.exists(os.path.join(folder, x)) and os.remove(os.path.join(folder, x))
        s = load(os.path.join(folder, name))
        edit(s)
        save(os.path.join(folder, name), s)
        spec, _, html = self.preset(kind, folder)
        with open(os.path.join(self.dir, kind, "data", "kpis.csv"), newline="", encoding="utf-8") as fh:
            return spec, html, {r["metric"]: r["value"] for r in csv.DictReader(fh)}

    @unittest.skipUnless(have("pipeline"), "pipeline example missing")
    def test_no_coverage_target_means_no_comparison(self):
        def none(s):
            for p in ("current", "next"):
                s["coverage"][p].update(target_coverage=None, late=False)
            s["coverage"].update(target_coverage=None, target_coverage_why_not="none of the week-3 pipeline closed won")
        spec, html, _ = self.edited("pipeline", os.path.join(EXAMPLES, "pipeline-forecast"), "pipeline_summary.json", none)
        text = json.dumps(spec)
        self.assertNotIn("the 0.0x", text)
        self.assertNotIn("needs 0.0x", text)
        self.assertNotIn("conversion history says is needed", text)
        self.assertIn("not assessed (none of the week-3 pipeline closed won)", text)

    @unittest.skipUnless(have("pipeline"), "pipeline example missing")
    def test_a_known_target_is_still_compared(self):
        spec, _, _ = self.edited("pipeline", os.path.join(EXAMPLES, "pipeline-forecast"), "pipeline_summary.json",
                                 lambda s: s["coverage"]["current"].update(late=False))
        self.assertIn("your week-3 conversion history says is needed", json.dumps(spec))

    def renewals(self, bands):
        def edit(s):
            s["health"].update(bands=bands, accounts_scored=sum(bands.values()))
            s.update(at_risk=[], at_risk_action=[])
            s["inputs"].pop("contacts", None)
        return self.edited("renewals", os.path.join(EXAMPLES, "renewals"), "renewals_summary.json", edit)

    def test_accounts_without_a_band_are_not_scored(self):
        spec, _, t = self.renewals({"not assessed": 5})
        self.assertEqual(t["at_risk"], "")
        self.assertNotIn("0 accounts need action", json.dumps(spec))
        self.assertIn("At-risk accounts are not assessed", json.dumps(spec))

    def test_scored_accounts_with_no_risk_are_a_real_zero(self):
        self.assertEqual(float(self.renewals({"Green": 4, "not assessed": 1})[2]["at_risk"]), 0)

    def onboarding(self, **sections):
        def edit(s):
            for k in ("provisioning", "onboarding", "handoff", "support"):
                s[k] = sections.get(k, {"status": "not assessed: no won deal in deals.csv"})
            s.update(findings=[], findings_by_check={})
        src = os.path.join(SKILLS_ROOT, "revops-onboarding-support", "examples", "output")
        return self.edited("onboarding_support", src, "onboarding_support_summary.json", edit, drop=("findings.csv",))

    def test_nothing_assessed_is_not_zero_findings(self):
        spec, _, t = self.onboarding()
        self.assertEqual(t["findings"], "")
        self.assertNotIn("0 delivery", json.dumps(spec))
        self.assertNotIn("Resolve 0", json.dumps(spec))

    def test_one_clean_section_is_zero_findings(self):
        self.assertEqual(float(self.onboarding(support={"status": "assessed", "unlinked_share": 0.0})[2]["findings"]), 0)


class Dates(unittest.TestCase):
    def tearDown(self):
        tables.DATE_ORDER, tables.OTHER_FILES = "auto", None

    def pages(self, *files, **top):
        with tempfile.TemporaryDirectory() as d:
            ws = []
            for i, days in enumerate(files):
                with open(os.path.join(d, f"f{i}.csv"), "w", encoding="utf-8") as fh:
                    fh.write("\n".join(["day,v"] + [f"{x},5" for x in days]))
                ws.append({"title": f"W{i}", "data": f"f{i}.csv", "type": "line", "x": "day", "y": "v"})
            with open(os.path.join(d, "dashboard.json"), "w", encoding="utf-8") as fh:
                json.dump({"title": "T", **top, "widgets": ws}, fh)
            return bd.prepare_page(bd.load_json(os.path.join(d, "dashboard.json")), d, 8)["widgets"]

    def test_a_chart_follows_the_other_file(self):
        a, b = self.pages(["25/01/2026", "26/01/2026"], ["03/02/2026", "04/02/2026"])
        self.assertIn("2026-02-03", json.dumps(b["data"]))
        self.assertIn("read day first, as in f0.csv", " ".join(b["notes"]))
        self.assertEqual(a["notes"], [])

    def test_a_set_order_that_does_not_fit_gives_no_time_axis(self):
        days = [f"01/{n}/2026" for n in range(13, 29)]
        w = self.pages(days + ["25/01/2026"], date_order="mdy")[0]             # 1 of 17
        self.assertNotIn("2026-01-13", json.dumps(w["data"]))
        self.assertIn("1 date is impossible in that order", " ".join(w["notes"]))
        w = self.pages(days + days + ["25/01/2026"], date_order="mdy")[0]      # 1 of 33
        self.assertIn("2026-01-13", json.dumps(w["data"]))

    def test_files_that_disagree_settle_nothing(self):
        w = self.pages(["25/01/2026"], ["01/26/2026"], ["03/02/2026", "04/02/2026"])[2]
        self.assertIn("2026-03-02", json.dumps(w["data"]))
        self.assertIn("2 dates with two readings (such as 03/04/2026), in 2 of 2 rows, were assumed to be month first",
                      " ".join(w["notes"]))


if __name__ == "__main__":
    unittest.main()
