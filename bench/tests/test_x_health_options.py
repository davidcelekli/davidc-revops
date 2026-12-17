"""Cohort-3 health matrix and unused-option lane: hand-worked oracle figures, determinism, size, valid jobs and checks, a
different matrix per company, segment books with known truth, and the option_coverage reader. No skill is run."""
import collections
import hashlib
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
for p in (BENCH / "gen", BENCH):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import common as cm  # noqa: E402
import ext_jobs  # noqa: E402
import option_coverage as C  # noqa: E402
from ext import health_flags as F, health_options as H, health_oracle as O, health_papers as Q, health_profiles as P, health_segments as G  # noqa: E402

WORLDS = ["tokenwharf", "medrovik", "podrelle"]   # usage-priced; two segments; seat-priced and small
TEMPLATE = re.compile(r"\{(\w+)\}")
RD = O.READINGS[0]


def digest(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


class ByHand(unittest.TestCase):
    """Figures worked out on paper from the method's text."""

    def test_weighted_score_leaves_missing_signals_out(self):
        # (30 x 50 + 15 x 100) / 45 = 66.67; 45 of 75 points of weight are there
        s, cov = O.weighted({"usage": 50, "nps": 100, "support": None}, {"usage": 30, "nps": 15, "support": 30})
        self.assertAlmostEqual(s, 66.6667, 3)
        self.assertAlmostEqual(cov, 0.6)
        self.assertEqual([O.band(80, 1), O.band(79.9, 1), O.band(60, 1), O.band(59.9, 1), O.band(90, 0.49)], ["Green", "Yellow", "Yellow", "Red", None])

    def test_auc_and_band(self):
        # leavers 10, 40; stayers 40, 80, 90: 10 beats three, 40 ties one and beats two: 5.5 of 6
        self.assertAlmostEqual(O.auc([(10, True), (40, True), (40, False), (80, False), (90, False)]), 5.5 / 6)
        lo, hi = O.coin_toss(10, 20)   # 1.96 x sqrt(31 / 2400) = 0.2228
        self.assertAlmostEqual(lo, 0.2772, 3)
        self.assertAlmostEqual(hi, 0.7228, 3)

    def test_lift(self):
        # lowest third holds 2 of the 3 leavers: (2/3) / (3/9) = 2
        self.assertAlmostEqual(O.third_lift([(i, i in (0, 1, 5)) for i in range(9)]), 2.0)
        self.assertIsNone(O.third_lift([(5, i < 3) for i in range(9)]), "no third can be cut from equal scores")

    def test_verdicts(self):
        rows = lambda sign: [(sign * i, i < 12) for i in range(36)]
        self.assertEqual(O.verdict(rows(1)), "predicts")
        self.assertEqual(O.verdict(rows(-1)), "points the wrong way")
        self.assertEqual(O.verdict([(i % 2, i % 3 == 0) for i in range(36)]), "predicts nothing")
        self.assertEqual(O.verdict([(i, i < 9) for i in range(36)]), "small sample", "nine events, the bar is ten")
        self.assertEqual(O.verdict([(i, i < 12) for i in range(29)]), "small sample", "29 accounts, the bar is thirty")

    def test_recommended_weights(self):
        # edges 0.30 and 0.10 share 100 as 75 and 25; the thin signal and the champion keep their start weight
        rows = {"usage": (0.8, "predicts"), "nps": (0.6, "predicts"), "support": (0.5, "predicts nothing"), "late_payment": (0.9, "small sample")}
        self.assertEqual(O.recommended(rows, {"usage": 30, "nps": 15, "support": 20, "late_payment": 10, "champion": 20}),
                         {"usage": 75, "nps": 25, "support": 0, "late_payment": 10, "champion": 20})

    def test_scaled_values(self):
        day = cm.day("2026-06-30")
        b = O.Book(day, {})
        b.raw = {"usage": {"a": {day: (30, 40)}}, "support": {"a": {day: 2}}, "nps": {"a": {day: 8}}, "late_payment": {"a": {day: 31}},
                 "active_users_trend": {"a": {day - 30: 50, day: 40}}}
        self.assertEqual([O.Book.scaled(b, s, "a", day, RD) for s in b.raw], [75.0, 70.0, 60.0, 10.0, 80.0])
        self.assertIsNone(b.scaled("nps", "a", day - 1, RD))

    def test_fit(self):
        self.assertIs(O.fits({"pricing": "usage"}, "seat_utilisation"), False)
        self.assertIs(O.fits({"pricing": "seat"}, "seat_utilisation"), True)
        self.assertIsNone(O.fits({}, "seat_utilisation"))
        self.assertEqual(O.start_weights({"pricing": "usage"}, ["usage", "seat_utilisation", "own"]), {"usage": 30, "seat_utilisation": 0, "own": 10})

    def test_contrast(self):
        self.assertAlmostEqual(Q.contrast("#000000", "#ffffff"), 21.0, 2)


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="hop-"))
        cls.out = {}
        for slug in WORLDS:
            w = json.loads((BENCH / "worlds" / slug / "world.json").read_text(encoding="utf-8"))
            before = json.dumps(w, sort_keys=True)
            cls.out[slug] = (H.build(w, cls.tmp / slug), cls.tmp / slug, w)
            assert json.dumps(w, sort_keys=True) == before, "the world was changed"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_same_bytes_twice(self):
        res, root, w = self.out["podrelle"]
        again = H.build(w, self.tmp / "again")
        self.assertEqual(digest(root), digest(self.tmp / "again"))
        self.assertEqual(json.dumps(res, sort_keys=True).replace(str(root), ""), json.dumps(again, sort_keys=True).replace(str(self.tmp / "again"), ""))

    def test_size_limit(self):
        for slug, (_, root, _) in self.out.items():
            self.assertLess(sum(p.stat().st_size for p in root.rglob("*") if p.is_file()), 2.5e6, slug)

    def test_jobs_are_valid_and_checks_have_one(self):
        for slug, (res, _, _) in self.out.items():
            keys = [(j["skill"], j["run"]) for j in res["jobs"]]
            self.assertEqual(len(keys), len(set(keys)))
            self.assertEqual(ext_jobs.validate(res["jobs"]), [], slug)
            for j in res["jobs"]:
                self.assertTrue(j["run"].startswith("x-"))
            ids = [c["id"] for c in res["checks"]]
            self.assertEqual([i for i, n in collections.Counter(ids).items() if n > 1], [], slug)
            for c in res["checks"]:
                self.assertIn((c["skill"], c["run"]), keys, c["id"])
                if c["expect"].get("hit") is False:
                    self.assertTrue(c.get("requires"), c["id"])

    def test_two_companies_get_different_matrices(self):
        seen = {s: {(c["finding_type"], json.dumps(c["locate"], sort_keys=True), json.dumps(c["expect"], sort_keys=True))
                    for c in res["checks"] if c["finding_type"].startswith("hm_")} for s, (res, _, _) in self.out.items()}
        self.assertGreater(len(seen["tokenwharf"] - seen["podrelle"]), 20)
        self.assertGreater(len(seen["podrelle"] - seen["tokenwharf"]), 20)

    def test_nothing_sends(self):
        for res, _, _ in self.out.values():
            for j in res["jobs"]:
                for s in j["steps"]:
                    argv = [str(a) for a in s["argv"]]
                    if "--execute" in argv:
                        self.assertIn("offline", argv, "only through the helper that takes the key and the address away")

    def test_segment_books_hold_their_truth(self):
        o = H.Lane(self.out["medrovik"][2], self.tmp / "segments")
        b, truth = G.segment_book(o)
        one, two = truth["large"]
        for signal, parts in G.PARTS.items():
            for seg, part in zip((one, two), parts):
                for rd in O.READINGS:
                    self.assertEqual(G.verdict(b, signal, truth["segments"][seg], rd), G.WANTS[part], (signal, seg))
        self.assertEqual(len(truth["none"]), 3)
        self.assertEqual(len(truth["conflicting"]), 1)
        own = {a["name"]: a["segment"] for a in o.w["accounts"]}
        self.assertTrue(all(own[a] == s for s, names in truth["segments"].items() for a in names), "the segment is the CRM's own")


class Roster(unittest.TestCase):
    def test_every_cohort_company_has_a_profile_and_options_are_spread(self):
        co = [c["slug"] for c in json.loads((BENCH / "roster.json").read_text(encoding="utf-8"))["companies"] if c.get("cohort") == 3]
        for slug in co:
            self.assertIn(slug, P.FITS)
        for fn, gap in ((F, 1), (Q, 3)):
            for i in range(3):
                self.assertGreaterEqual(sum((n // gap + i) % 3 == 0 for n in range(len(co))), 6, fn.__name__)


class OptionCoverage(unittest.TestCase):
    KNOWN = {"a/scripts/run.py": {"--in", "--spare"}, "a/scripts/idle.py": {"--x"}}

    def test_reads_flags(self):
        self.assertEqual(C.ts_flags('const USAGE = "run --in FILE";\nconst a = parseArgs(argv, ["out"], { k: "number" });'), {"--in", "--out", "--k"})

    def test_unused_stale_and_unread(self):
        used = C.uses([("job", ["python3", "/s/a/scripts/run.py", "--in", "f", "--ghost=1"])], self.KNOWN)
        unused, stale, unread = C.report(self.KNOWN, used, {})
        self.assertEqual((unused, stale, unread), (["a/scripts/run.py --spare", "a/scripts/idle.py"], [], ["a/scripts/run.py --ghost"]))
        unused, stale, _ = C.report(self.KNOWN, used, {"a/scripts/run.py --spare": "why", "a/scripts/idle.py": " ", "a/scripts/run.py --in": "old", "gone.py": "x"})
        self.assertEqual(unused, ["a/scripts/idle.py"], "an empty reason is no reason")
        self.assertEqual([s.split(":")[0] for s in stale], ["a/scripts/run.py --in", "gone.py"])

    def test_every_exemption_has_a_reason_and_names_something_real(self):
        found = C.scripts()
        for name, why in json.loads((BENCH / "option_exemptions.json").read_text(encoding="utf-8")).items():
            self.assertGreater(len(why.split()), 4, name)
            self.assertIn(name.split(" ")[0], found)


if __name__ == "__main__":
    unittest.main()
