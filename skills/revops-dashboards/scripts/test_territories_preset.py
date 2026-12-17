#!/usr/bin/env python3
"""The territories preset on the skill's newer summary fields: the run's currency, the quota check, hire counts
beyond the team multiple, and likely house or catch-all owners.

fixtures/territories_house/ is real revops-territories output: three Mid-market reps with a 100,000 quota each
and a no-quota, no-segment CEO holding 30 companies (a likely house owner, left out of the means and moves), a
10,000,000 target (quotas cover 0.03x of it) and every hire option above 3x the team. Regenerate with the
territories skill on the HouseRun input in its test_review_round2.py, `--target 10000000 --as-of 2026-12-01` and
config {"expected_attainment": 100}.
Run: python3 -m unittest test_territories_preset.py (from this folder)."""

import csv
import json
import os
import shutil
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_presets import EXAMPLES, FOLDERS, Base, have, load, save  # noqa: E402

HOUSE = os.path.join(HERE, "fixtures", "territories_house")


class TerritoriesBase(Base):
    def copy(self, src, edit=None, card_edit=None):
        folder = os.path.join(self.dir, "src")
        shutil.copytree(src, folder)
        if edit:
            p = os.path.join(folder, "territories_summary.json")
            s = load(p)
            edit(s)
            save(p, s)
        if card_edit:
            p = os.path.join(folder, "balance_scorecard.csv")
            with open(p, newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            cols = list(rows[0])
            for r in rows:
                card_edit(r)
            with open(p, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, cols)
                w.writeheader()
                w.writerows(rows)
        return folder

    def build(self, folder):
        spec, _, html = self.preset("territories", folder)
        return spec, html

    def tile(self, spec, frag="capacity"):
        return [w for w in spec["widgets"] if w["type"] == "kpi" and frag in w["title"].lower()][0]

    def chart(self, spec, wid="potential-vs-peer"):
        return [w for w in spec["widgets"] if w.get("id") == wid][0]

    def drawn_reps(self, spec):
        with open(os.path.join(self.dir, "territories", self.chart(spec)["data"]), newline="", encoding="utf-8") as fh:
            return [r["rep"] for r in csv.DictReader(fh)]


@unittest.skipUnless(have("territories"), "examples/territories missing")
class Currency(TerritoriesBase):
    def run_in(self, code, mixed=False):
        def edit(s):
            s["currency"] = code
            s["currency_check"] = {"code": code, "source": "--currency" if code else "several stated",
                                   "found": ["EUR", "GBP"] if mixed else [code], "mixed": mixed, "conflict": []}
        return self.build(self.copy(os.path.join(EXAMPLES, FOLDERS["territories"]), edit))

    def money_formats(self, spec):
        fmts = {w.get("format") for w in spec["widgets"]}
        for w in spec["widgets"]:
            fmts |= {c.get("format") for c in w.get("columns", []) if isinstance(c, dict)}
        return {f for f in fmts if f and ("0.0a" in f or "0,0" in f) and f not in ("0,0",)}

    def test_euro_run_uses_the_euro_sign(self):
        spec, html = self.run_in("EUR")
        self.common(spec, html)
        self.assertIn('<p class="kpi-value">€', html)
        self.assertEqual(self.tile(spec)["format"], "€0.0a")
        self.assertEqual(self.money_formats(spec), {"€0.0a", "€0,0"})
        self.assertNotIn("$", json.dumps(spec))

    def test_other_currency_names_its_code(self):
        spec, html = self.run_in("CAD")
        t = self.tile(spec)
        self.assertEqual(t["format"], "0.0a")
        self.assertIn("(CAD)", t["title"])
        self.assertNotIn("$", json.dumps(spec))

    def test_mixed_run_has_no_sign_and_names_the_territories_run(self):
        spec, html = self.run_in(None, mixed=True)
        self.assertEqual(self.tile(spec)["format"], "0.0a")
        self.assertNotIn("$", json.dumps(spec))
        self.assertIn("several currencies (EUR, GBP)", spec["notes"])
        self.assertIn("territories run", spec["notes"])
        self.assertNotIn("pipeline", spec["notes"].lower())

    def test_no_currency_stated_keeps_the_dollar(self):
        spec, _ = self.build(os.path.join(EXAMPLES, FOLDERS["territories"]))
        self.assertEqual(self.tile(spec)["format"], "$0.0a")
        self.assertEqual(self.tile(spec)["title"], "Capacity vs target")
        self.assertNotIn("notes", spec)


@unittest.skipUnless(have("territories"), "examples/territories missing")
class Leaders(TerritoriesBase):
    def test_a_leader_the_run_left_out_is_not_drawn(self):
        src = os.path.join(EXAMPLES, FOLDERS["territories"])
        name = self.drawn_reps(self.build(src)[0])[0]

        def edit(applied):
            def f(s):
                s["balance"].update(left_out=[{"rep": name, "role": "CEO", "reason": "role CEO, no quota"}], left_out_applied=applied)
            return f
        shutil.rmtree(os.path.join(self.dir, "territories"))
        spec, _ = self.build(self.copy(src, edit(True)))
        self.assertNotIn(name, self.drawn_reps(spec))
        self.assertIn(f"{name} is left out: accounts but no quota", self.chart(spec)["note"])
        shutil.rmtree(os.path.join(self.dir, "territories"))
        shutil.rmtree(os.path.join(self.dir, "src"))
        self.assertIn(name, self.drawn_reps(self.build(self.copy(src, edit(False)))[0]))     # counted as a rep: drawn


def with_gap(s):
    """The example's capacity set to a plain gap (the territories example itself may be covered)."""
    s["capacity"].update(status="gap", gap=570350.0, quota_shortfall=False, max_plausible_hires=66,
                         hires=[{"start": "beginning of the plan year", "contribution_each": 834190.0,
                                 "hires_for_gap": 1, "backfills": 0, "hires_needed": 1,
                                 "exceeds_team_multiple": False}])


@unittest.skipUnless(have("territories"), "examples/territories missing")
class CapacityTile(TerritoriesBase):
    def test_plain_gap_still_shows_the_hire_count(self):
        spec, _ = self.build(self.copy(os.path.join(EXAMPLES, FOLDERS["territories"]), with_gap))
        self.assertEqual(self.tile(spec)["detail"], "1 hire(s) close the gap")

    def test_hires_that_would_remake_the_team_read_as_the_gap(self):
        def edit(s):
            with_gap(s)
            s["capacity"]["hires"][0].update(hires_needed=27, shows_gap_only=True)
            s["capacity"]["reps_active"] = 20
        spec, _ = self.build(self.copy(os.path.join(EXAMPLES, FOLDERS["territories"]), edit))
        d = self.tile(spec)["detail"]
        self.assertIn("27 hires for a team of 20", d)
        self.assertIn("check the target, quotas and ramp first", d)

    def test_older_output_without_the_new_fields_keeps_the_hire_count(self):
        def edit(s):
            with_gap(s)
            for k in ("quota_shortfall", "max_plausible_hires"):
                s["capacity"].pop(k, None)
            for h in s["capacity"]["hires"]:
                h.pop("exceeds_team_multiple", None)
        spec, _ = self.build(self.copy(os.path.join(EXAMPLES, FOLDERS["territories"]), edit))
        self.assertEqual(self.tile(spec)["detail"], "1 hire(s) close the gap")

    def test_quota_shortfall_says_quotas_cover_only_part_of_target(self):
        spec, _ = self.build(HOUSE)
        d = self.tile(spec)["detail"]
        self.assertIn("quotas cover only 0.03x of target", d.lower())
        self.assertNotRegex(d, r"\d+ hire")

    def test_a_count_beyond_the_team_multiple_is_never_the_headline(self):
        def edit(s):
            with_gap(s)
            for h in s["capacity"]["hires"]:
                h["hires_needed"], h["exceeds_team_multiple"] = 90, True
            s["capacity"]["max_plausible_hires"] = 66
        spec, _ = self.build(self.copy(os.path.join(EXAMPLES, FOLDERS["territories"]), edit))
        d = self.tile(spec)["detail"]
        self.assertNotIn("90", d)
        self.assertIn("more than 66 hires", d)

    def test_shortfall_without_a_ratio_or_a_gap_still_says_so(self):
        def edit(s):
            s["capacity"].update(quota_shortfall=True, status="covered")
            s["capacity"].pop("quota_to_target", None)
        spec, _ = self.build(self.copy(os.path.join(EXAMPLES, FOLDERS["territories"]), edit))
        self.assertEqual(self.tile(spec)["detail"], "Quotas fall short of the target: set quotas before hiring")

    def test_shortfall_wins_over_the_hire_count(self):
        def edit(s):
            s["capacity"]["quota_shortfall"], s["capacity"]["quota_to_target"] = True, 0.5
        spec, _ = self.build(self.copy(os.path.join(EXAMPLES, FOLDERS["territories"]), edit))
        d = self.tile(spec)["detail"]
        self.assertIn("quotas cover only 0.5x of target", d.lower())
        self.assertNotIn("hire(s) close the gap", d)


class HouseOwners(TerritoriesBase):
    def test_excluded_house_owner_is_not_drawn_or_targeted(self):
        spec, html = self.build(HOUSE)
        self.common(spec, html)
        self.assertNotIn("CEO", self.drawn_reps(spec))
        w = self.chart(spec)
        self.assertNotIn("CEO", w["title"])
        self.assertNotIn("CEO", w.get("highlight") or [])
        self.assertIn("CEO", w["note"])
        self.assertIn("house", w["note"].lower())
        self.assertIn("not targeted by the moves", w["note"])
        self.assertIn("CEO, likely house account, is not drawn and not targeted", w["so_what"])
        self.assertIn("not drawn and not targeted", html)
        ba = self.chart(spec, "before-after")
        self.assertIn("leave 0 outside", ba["title"])
        fix = [s for s in spec["sections"] if s["id"] == "fix"][0]
        self.assertIn("leave 0 reps outside", fix["claim"])
        where = [s for s in spec["sections"] if s["id"] == "where"][0]
        self.assertNotIn("CEO", where.get("highlight") or [])
        self.assertIn("2 of 3 reps", where["claim"])
        self.assertFalse([t for t in spec["takeaways"] if "CEO" in t and "+200%" in t])
        inside = self.tile(spec, "inside")
        with open(os.path.join(self.dir, "territories", inside["data"]), newline="", encoding="utf-8") as fh:
            k = {r["metric"]: r for r in csv.DictReader(fh)}
        self.assertEqual((float(k["in_band"]["value"]), float(k["in_band"]["target"])), (1, 3))
        self.assertEqual(self.chart(spec, "scorecard")["title"], "Balance scorecard, all 4 reps")

    def test_balanced_house_owner_stays_drawn_and_is_marked(self):
        def edit(s):
            s["balance"]["house_owners_excluded"] = False
        spec, _ = self.build(self.copy(HOUSE, edit))
        self.assertIn("CEO", self.drawn_reps(spec))
        w = self.chart(spec)
        self.assertIn("CEO", w["note"])
        self.assertIn("house", w["note"].lower())
        self.assertNotIn("not targeted", w["note"])
        self.assertNotIn("CEO", w["so_what"])

    def test_scorecard_flag_alone_is_read(self):
        def edit(s):
            s["balance"].pop("house_owners", None)
        spec, _ = self.build(self.copy(HOUSE, edit))
        self.assertNotIn("CEO", self.drawn_reps(spec))

    @unittest.skipUnless(have("territories"), "examples/territories missing")
    def test_older_output_without_house_fields_draws_everyone(self):
        def edit(s):
            for k in ("house_owners", "house_owners_excluded"):
                s["balance"].pop(k, None)
        spec, _ = self.build(self.copy(os.path.join(EXAMPLES, FOLDERS["territories"]), edit))
        self.assertIn("R12", self.drawn_reps(spec))
        self.assertNotIn("house", (self.chart(spec).get("note") or "").lower())


def shown_text(spec):
    """Every string a reader sees on the dashboard: titles, notes, takeaways, missing notes and the like."""
    keys = {"title", "subtitle", "claim", "text", "so_what", "note", "takeaways", "detail", "missing", "period",
            "target_source", "source"}
    out = []

    def walk(x, show):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, show or k in keys)
        elif isinstance(x, list):
            for v in x:
                walk(v, show)
        elif show and isinstance(x, str):
            out.append(x)
    walk(spec, False)
    return "\n".join(out)


def reader_leaks(text):
    """Settings and flags a business reader can't act on (LLM judge, f50b territories dashboards)."""
    import re
    keys = [k for k in ("exclude_house_owners", "rep_attrition_pct", "segment_by") if k in text]
    return keys + sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", text)))


class ReaderFacing(TerritoriesBase):
    def test_no_history_note_and_balanced_house_owner_name_no_setting_or_flag(self):
        spec, _ = self.build(self.copy(HOUSE))
        text = shown_text(spec)
        self.assertIn("Segment separation: no cut separates any outcome metric", text)
        self.assertEqual(reader_leaks(text), [])

        def edit(s):
            s["balance"]["house_owners_excluded"] = False
        spec, _ = self.build(self.copy_again(HOUSE, edit))
        text = shown_text(spec)
        self.assertIn("balanced like any rep", text)
        self.assertEqual(reader_leaks(text), [])

    def copy_again(self, src, edit):
        shutil.rmtree(os.path.join(self.dir, "src"), ignore_errors=True)
        shutil.rmtree(os.path.join(self.dir, "territories"), ignore_errors=True)
        return self.copy(src, edit)


if __name__ == "__main__":
    unittest.main()
