"""The key of the new outputs: its arithmetic against figures worked out by hand, and what it builds for every cohort 3 company.
No skill is run here."""
import datetime as dt
import hashlib
import json
import math
import re
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BENCH / "gen"), str(BENCH)]

import common as cm  # noqa: E402
import ext_jobs  # noqa: E402
from ext import new_common as nc  # noqa: E402
from ext import new_desk, new_money, new_outputs  # noqa: E402

WIKI_DIR = BENCH.parent / "skills" / "revops-complete-audit" / "references" / "wiki"
SLUGS = [c["slug"] for c in json.loads((BENCH / "roster.json").read_text())["companies"] if c.get("cohort") == 3]


def world(slug):
    return json.loads((BENCH / "worlds" / slug / "world.json").read_text(encoding="utf-8"))


def digest(folder):
    h = hashlib.sha256()
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(folder)).encode() + p.read_bytes())
    return h.hexdigest()


class ByHand(unittest.TestCase):
    def test_business_hours(self):
        t = dt.datetime.fromisoformat
        self.assertEqual(nc.business_hours(t("2026-09-04 15:00"), t("2026-09-07 11:00")), 4)  # Friday 2 h, Monday 2 h
        self.assertEqual(nc.business_hours(t("2026-09-05 10:00"), t("2026-09-06 18:00")), 0)  # a weekend
        self.assertEqual(nc.business_hours(t("2026-09-07 07:00"), t("2026-09-08 19:00")), 16)  # before opening, after closing

    def test_clock_spends_the_office_time_it_was_given(self):
        start = dt.datetime(2026, 9, 4, 16, 30)
        for steps in (1, 5, 14, 90):
            self.assertAlmostEqual(nc.business_hours(start, new_desk.clock(None, start, steps)), steps / 10, 9)

    def test_p90_is_the_nearest_rank(self):
        self.assertEqual(nc.p90(range(1, 12)), 10)
        self.assertEqual(nc.p90(range(1, 11)), 10)
        self.assertEqual(nc.p90([7]), 7)

    def test_wilson(self):
        low, high = nc.wilson(8, 10)
        self.assertAlmostEqual(low, 0.4902, 4)
        self.assertAlmostEqual(high, 0.9433, 4)

    def test_two_proportions(self):
        # 10 of 100 against 20 of 100: pooled 0.15, z = 0.1 / sqrt(0.15 x 0.85 x 0.02) = 1.9803
        self.assertAlmostEqual(nc.two_proportions(10, 100, 20, 100), math.erfc(1.980295 / math.sqrt(2)), 5)
        self.assertEqual(nc.two_proportions(0, 40, 0, 40), 1)

    def test_fiscal_labels(self):
        d = cm.day
        self.assertEqual(nc.fy_label(d("2026-11-15"), 1), "2026-Q4")
        self.assertEqual(nc.fy_label(d("2026-11-15"), 2), "FY2027-Q4")
        self.assertEqual(nc.fy_label(d("2026-04-30"), 2), "FY2027-Q1")
        self.assertEqual(nc.fy_label(d("2026-09-30"), 10), "FY2026-Q4")

    def test_unbilled_fills_the_oldest_period_first(self):
        # two yearly fees of 365; 400 billed: 35 of the second is paid. On 31 October 2026 the second runs 1 July 2026 to 30 June 2027
        periods = new_money.schedule(cm.day("2025-07-01"), 24, 12)
        total, soon = new_money.unbilled_after(periods, 365, 400, cm.day("2026-10-31"), cm.day("2027-10-31"))
        self.assertAlmostEqual(total, 330)
        self.assertAlmostEqual(soon, 330 * 242 / 365)  # 1 November to 30 June is 242 days

    def test_unbilled_beyond_the_twelve_months_is_not_current(self):
        periods = new_money.schedule(cm.day("2026-11-01"), 24, 12)
        self.assertEqual(new_money.unbilled_after(periods, 100, 0, cm.day("2026-10-31"), cm.day("2027-10-31")), (200, 100))

    def test_a_tie_and_a_lookalike_are_drawn_again(self):
        for bad in (lambda: nc.rnd(0.25, 1), lambda: nc.apart(100, 101)):
            self.assertRaises(nc.Retry, bad)
        self.assertEqual(nc.rnd(0.26, 1), 0.3)

    def test_zero_is_matched_exactly(self):
        self.assertEqual(nc.exactly(nc.ptr("/a"), 0), {"kind": "json_value", "pointer": "/a", "equals": 0})
        self.assertEqual(nc.exactly(nc.row("n", id="x"), 0)["match"], {"id": "x", "n": 0})


class Built(unittest.TestCase):
    """Every cohort 3 company, built once."""
    @classmethod
    def setUpClass(cls):
        cls.out, cls.same, cls.size = {}, {}, {}
        for i, slug in enumerate(SLUGS):
            w = world(slug)
            before = json.dumps(w, sort_keys=True)
            with tempfile.TemporaryDirectory() as a:
                cls.out[slug] = new_outputs.build(w, a)
                files = [p for p in Path(a).rglob("*") if p.is_file()]
                cls.size[slug] = sum(p.stat().st_size for p in files)
                cls.names = [str(p.relative_to(a)) for p in files]
                for j in cls.out[slug]["jobs"]:
                    for arg in j["steps"][0]["argv"]:
                        if arg.startswith("{data}/") and not (Path(a) / arg[7:]).is_file():
                            raise AssertionError(f"{slug}: {arg} was not written")
                if i % 10 == 0:
                    with tempfile.TemporaryDirectory() as b:
                        again = new_outputs.build(w, b)
                        cls.same[slug] = digest(a) == digest(b) and again == cls.out[slug]
            if json.dumps(w, sort_keys=True) != before:
                raise AssertionError(f"{slug}: the world was changed")

    def checks(self):
        return ((s, c) for s, o in self.out.items() for c in o["checks"])

    def test_same_bytes_twice(self):
        self.assertTrue(self.same and all(self.same.values()), self.same)

    def test_size(self):
        self.assertLess(max(self.size.values()), 2_500_000)

    def test_jobs(self):
        for slug, o in self.out.items():
            runs = [(j["skill"], j["run"]) for j in o["jobs"]]
            self.assertFalse(ext_jobs.validate(o["jobs"]), slug)
            self.assertEqual(len(runs), len(set(runs)), slug)
            for j in o["jobs"]:
                self.assertRegex(j["run"], r"^x-new-[a-z0-9-]+$")
                self.assertEqual(j["phase"], 4)
            self.assertTrue({(c["skill"], c["run"]) for c in o["checks"]} <= set(runs), slug)

    def test_checks_are_well_formed(self):
        for slug, o in self.out.items():
            ids = [c["id"] for c in o["checks"]]
            self.assertEqual(len(ids), len(set(ids)), slug)
            for c in o["checks"]:
                self.assertRegex(c["id"], r"^[A-Za-z0-9_.:-]+$")
                self.assertIn("wiki=" + new_outputs.WIKI[c["finding_type"]], c["note"])
                if c["expect"].get("hit") is False:
                    self.assertTrue(c.get("requires"), c["id"])
                if "value" in c["expect"]:
                    self.assertEqual(c["class"], "numeric")
                    self.assertIn("field" if c["locate"]["kind"] != "json_value" else "pointer", c["locate"], c["id"])

    def test_spread(self):
        n, where, kinds = defaultdict(int), defaultdict(set), defaultdict(set)
        for slug, c in self.checks():
            n[c["finding_type"]] += 1
            where[c["finding_type"]].add(slug)
            kinds[c["finding_type"]].add(c["class"])
        self.assertEqual(set(n), set(new_outputs.WIKI))
        for k in n:
            self.assertGreaterEqual(n[k], 8, k)
            self.assertGreaterEqual(len(where[k]), 6, k)
            if k != "new_lead_skipped_stage":  # one figure, in a run of its own
                self.assertIn("decoy", kinds[k], k)

    def test_pages_exist(self):
        for page in new_outputs.WIKI.values():
            self.assertTrue((WIKI_DIR / page).is_file(), page)
        self.assertLessEqual(set(new_outputs.GAPS), set(new_outputs.WIKI))

    def test_currencies_are_kept_apart(self):
        many = [s for s in SLUGS if len(world(s)["company"]["currencies"]) > 1]
        self.assertGreaterEqual(len(many), 6)
        for s in many:
            ids = " ".join(c["id"] for c in self.out[s]["checks"])
            self.assertIn("currencies-added", ids)
            self.assertIn("two-currencies", ids)

    def test_no_skill_is_imported(self):
        for p in (BENCH / "gen" / "ext").glob("new_*.py"):
            found = set(re.findall(r"^\s*(?:from|import) (\w+)", p.read_text(encoding="utf-8"), re.M))
            self.assertLessEqual(found, {"csv", "datetime", "io", "json", "math", "statistics", "pathlib", "common", "ext"}, p.name)


if __name__ == "__main__":
    unittest.main()
