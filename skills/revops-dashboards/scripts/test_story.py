#!/usr/bin/env python3
"""Story sections: validation, layout, rendering and the linked highlight."""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dashboard as bd  # noqa: E402
import story  # noqa: E402

JS = os.path.join(os.path.dirname(HERE), "assets", "dashboard.js")
NODE = shutil.which("node")


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-story-")
        self.addCleanup(shutil.rmtree, self.dir)
        with open(os.path.join(self.dir, "d.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["rep", "amount", "deals"])
            w.writerows([["R01", 10, 2], ["R02", 30, 5], ["R03", 20, 1]])

    def spec(self, sections=None, extra=()):
        ws = [{"type": "kpi", "id": "k1", "title": "Total", "value": 60, "explains": "why"},
              {"type": "hbar", "id": "a", "title": "R02 leads with 30", "data": "d.csv", "x": "rep", "y": "amount"},
              {"type": "column", "id": "b", "title": "R02 has 5 deals", "data": "d.csv", "x": "rep", "y": "deals"},
              {"type": "table", "id": "t", "title": "3 reps", "data": "d.csv"}] + list(extra)
        return {"title": "T", "widgets": ws, "sections": sections if sections is not None else [
            {"id": "why", "title": "Why", "claim": "R02 brings 30 of 60.", "widgets": ["a", "b"], "highlight": ["R02"]},
            {"id": "act", "title": "What to do", "claim": "Review 3 reps.", "widgets": ["t"]}]}

    def errors(self, spec):
        return bd.validate_spec(spec, self.dir)


class Validation(Base):
    def test_good_spec(self):
        self.assertEqual(self.errors(self.spec()), [])

    def test_every_widget_in_exactly_one_section(self):
        s = self.spec()
        s["sections"][1]["widgets"] = []
        self.assertTrue(any("belongs to one section" in e or "list of widget ids" in e for e in self.errors(s)))
        s = self.spec()
        s["sections"][1]["widgets"] = ["t", "a"]
        self.assertTrue(any("already in section" in e for e in self.errors(s)))

    def test_claim_needs_a_number(self):
        s = self.spec()
        s["sections"][0]["claim"] = "R-two leads."
        self.assertTrue(any("claim" in e for e in self.errors(s)))

    def test_caps(self):
        extra = [{"type": "hbar", "id": f"x{i}", "title": f"{i}", "data": "d.csv", "x": "rep", "y": "deals"} for i in range(2)]
        s = self.spec(extra=extra)
        s["sections"][0]["widgets"] += ["x0", "x1"]
        self.assertTrue(any("more than 3 charts" in e for e in self.errors(s)))
        s = self.spec(extra=extra)
        s["sections"] += [{"id": f"s{i}", "title": "S", "claim": f"{i} things.", "widgets": [f"x{i}"]} for i in range(2)]
        s["sections"].append({"id": "s9", "title": "S", "claim": "1.", "widgets": ["t"]})
        s["sections"][1]["widgets"] = []
        self.assertTrue(any("cap is 4" in e for e in self.errors(s)))

    def test_kpi_tiles_stay_out_of_sections_and_may_link_to_one(self):
        s = self.spec()
        s["sections"][1]["widgets"].append("k1")
        self.assertTrue(any("KPI tile" in e for e in self.errors(s)))


class Layout(Base):
    def test_blocks_stack_in_reading_order(self):
        page = bd.prepare_page(self.spec(), self.dir)
        rows = {m["id"]: m["pos"] for m in page["widgets"]}
        self.assertEqual(rows["k1"]["row"], 0)
        self.assertGreaterEqual(rows["a"]["row"], rows["k1"]["row"] + rows["k1"]["sizeY"])
        self.assertGreaterEqual(rows["t"]["row"], rows["a"]["row"] + rows["a"]["sizeY"])

    def test_section_highlight_reaches_each_chart(self):
        page = bd.prepare_page(self.spec(), self.dir)
        for m in page["widgets"]:
            if m["id"] in ("a", "b"):
                self.assertEqual(m["opts"]["highlight"], ["R02"], m["id"])

    def test_render(self):
        s = self.spec()
        s["sections"].append({"id": "more", "title": "More detail", "claim": "1 extra chart.", "widgets": ["x0"], "more": True})
        s["widgets"].append({"type": "column", "id": "x0", "title": "3 reps", "data": "d.csv", "x": "rep", "y": "amount",
                             "subtitle": "Amount ($)"})
        html = bd.render_html(bd.prepare_page(s, self.dir), bd.pc.merge_theme({}))
        self.assertIn('<section class="story" id="why"', html)
        self.assertIn('<p class="claim">R02 brings 30 of 60.</p>', html)
        self.assertIn('<details class="story more" id="more">', html)
        self.assertIn('<p class="w-sub">Amount ($)</p>', html)
        self.assertIn('href="#why"', html)
        self.assertLess(html.index('id="why"'), html.index('id="act"'))
        self.assertLess(html.index('id="act"'), html.index('id="more"'))

    def test_budget(self):
        self.assertEqual(story.budget(self.spec()), {"kpi": 1, "charts": 2, "tables": 1})


TEMPLATES = [os.path.join(os.path.dirname(HERE), "templates", n) for n in ("dashboard.json", "revenue_overview.json")]
RAW = re.compile(r"_|\w:\w")


class Templates(unittest.TestCase):
    """Both shipped templates follow the same story rules as the presets."""

    def each(self):
        for path in TEMPLATES:
            yield os.path.basename(path), bd.load_json(path), os.path.dirname(path)

    def test_budget_sections_and_ending(self):
        for name, spec, base in self.each():
            with self.subTest(template=name):
                self.assertEqual(bd.validate_spec(spec, base), [])
                b = story.budget(spec)
                for k, cap in story.BUDGET.items():
                    self.assertLessEqual(b[k], cap, k)
                main = [s for s in spec["sections"] if not s.get("more")]
                self.assertTrue(2 <= len(main) <= story.MAX_SECTIONS)
                last = [w["type"] for w in spec["widgets"] if w.get("id") in main[-1]["widgets"]]
                self.assertEqual(last, ["table"], "the story ends with one action table")
                self.assertTrue(spec["subtitle"].endswith("?"))
                for s in spec["sections"]:
                    self.assertRegex(s["claim"], r"\d", s["id"])

    def test_titles_have_numbers_and_plain_words(self):
        for name, spec, base in self.each():
            seen = set()
            for w in spec["widgets"]:
                if w["type"] in ("kpi", "text"):
                    continue
                with self.subTest(template=name, widget=w["id"]):
                    self.assertRegex(w["title"], r"\d")
                    for k in ("title", "subtitle", "x_label", "y_label"):
                        self.assertIsNone(RAW.search(w.get(k) or ""), f"{k}: {w.get(k)}")
                    key = json.dumps([w["type"], w.get("data"), w.get("x"), w.get("y"), w.get("value"), w.get("step")])
                    self.assertNotIn(key, seen, "one question per chart")
                    seen.add(key)
            page = bd.prepare_page(spec, base)
            for m in page["widgets"]:
                for col in m.get("table") or []:
                    self.assertIsNone(RAW.search(col.get("label") or ""), f"{name}: {m['title']}: {col}")


class TemplateData(unittest.TestCase):
    def test_deep_discount_list_is_derived_from_the_deals_file(self):
        base = os.path.join(os.path.dirname(HERE), "templates", "data")
        with open(os.path.join(base, "deals.csv"), encoding="utf-8") as fh:
            deals = list(csv.DictReader(fh))
        with open(os.path.join(base, "open_deep_discounts.csv"), encoding="utf-8") as fh:
            got = list(csv.DictReader(fh))
        want = sorted((d for d in deals if d["stage"] in ("Proposal", "Negotiation") and float(d["discount_pct"]) >= 20),
                      key=lambda d: (-float(d["discount_pct"]), d["deal_id"]))
        self.assertEqual(got, want)
        spec = bd.load_json(TEMPLATES[0])
        w = next(x for x in spec["widgets"] if x.get("id") == "deep-discounts")
        total = sum(float(d["amount"]) for d in got)
        self.assertIn(f"Review {len(got)} open deals", w["title"])
        self.assertIn(f"${round(total / 1000)}k", w["title"])
        smb = sum(d["segment"] == "Startups" for d in got)
        self.assertIn(f"{smb} of the {len(got)} are Startups", w["so_what"])


class LinkedHighlight(unittest.TestCase):
    def test_wired_in_the_runtime(self):
        with open(JS, encoding="utf-8") as fh:
            src = fh.read()
        body = src[src.index("function interact("):src.index("// ---------- shared chart pieces")]
        for needle in ("linkSection(plot", "pickInSection(plot", '"data-entity"', 'k === "Enter"', 'svg.on("click"'):
            self.assertIn(needle, body)
        self.assertIn('class: "note narrow"', src)
        self.assertIn("plot._link = cross ?", src)  # lines and areas follow with their crosshair
        self.assertIn("svg.parentNode._link(entity)", src)

    @unittest.skipUnless(NODE, "node not installed")
    def test_entity_and_narrowing(self):
        script = ("const api = require(%s);" % json.dumps(JS) +
                  "const rows=[{rep:'R01',a:1},{rep:'R02',a:2}];"
                  "process.stdout.write(JSON.stringify([api.entityOf({head:'R03 \\u00b7 total $1m'}), api.entityOf({head:'R01'}),"
                  "api.entityOf({entity:'X', head:'Y'}), api.narrowRows(rows,'R02'), api.narrowRows(rows,'R09')]));")
        p = subprocess.run([NODE, "-e", script], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        got = json.loads(p.stdout)
        self.assertEqual(got[:3], ["R03", "R01", "X"])
        self.assertEqual(got[3], {"rows": [{"rep": "R02", "a": 2}], "applied": True})
        self.assertFalse(got[4]["applied"])


if __name__ == "__main__":
    unittest.main()
