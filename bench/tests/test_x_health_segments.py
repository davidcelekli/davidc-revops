"""Per-segment health matrix keys: hand-worked figures, determinism, valid jobs, and segments that really behave differently."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
for p in (BENCH / "gen", BENCH):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import ext_jobs  # noqa: E402
from ext import health_oracle as O, health_segment_checks as C  # noqa: E402


def world(slug):
    return json.loads((BENCH / "worlds" / slug / "world.json").read_text(encoding="utf-8"))


class ByHand(unittest.TestCase):
    def test_lift_shares_ties(self):
        self.assertAlmostEqual(C.lift([(5, i < 3) for i in range(9)]), 1.0, msg="the same for everyone")
        # 10 rows: lowest 4 = the one at 1 (left) and three of the five at 2 (two left): (1 + 3 x 2/5) / 4 over 3/10
        self.assertAlmostEqual(C.lift([(1, True)] + [(2, i < 2) for i in range(5)] + [(3, False)] * 4), 2.2 / 4 / 0.3)

    def test_gap_between_two_aucs(self):
        p = [(i, i < 10) for i in range(30)]   # se2 = 31 / (12 x 10 x 20) each; 1.96 x sqrt(2 x 0.0129167) = 0.315
        gap, line = C.significant(p, [(0, i < 10) for i in range(30)])
        self.assertAlmostEqual(gap, 0.5)
        self.assertAlmostEqual(line, 0.315, 3)


class Built(unittest.TestCase):
    def test_jobs_checks_and_bytes(self):
        for slug in ("korvanta", "satellune"):   # three segments; one
            with tempfile.TemporaryDirectory() as d:
                a, b = (C.build(world(slug), Path(d) / x) for x in "ab")
                self.assertEqual(json.dumps(a), json.dumps(b))
                self.assertEqual([p.read_bytes() for p in sorted((Path(d) / "a").rglob("*.*"))], [p.read_bytes() for p in sorted((Path(d) / "b").rglob("*.*"))])
            self.assertEqual(ext_jobs.validate(a["jobs"]), [])
            ids = [c["id"] for c in a["checks"]]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertTrue(all("requires" in c for c in a["checks"] if c["expect"].get("hit") is False))
            kinds = {c["finding_type"] for c in a["checks"]}
            self.assertEqual("hs_opposite_directions" in kinds, slug == "korvanta")
            self.assertIn("hs_no_small_difference", kinds)

    def test_the_segments_tell_different_stories(self):
        o = C.H.Lane(world("medrovik"), "/unused")
        t = C.book(o)
        for name, parts in t.parts.items():
            for seg, part in parts.items():
                self.assertEqual(t.views[seg].verdicts[t.own if name == "own" else name], C.WANT[part], (name, seg))
        self.assertTrue(all(len(v.cal[0][3]) >= O.BAR_N for s, v in t.views.items() if s in t.large))


if __name__ == "__main__":
    unittest.main()
