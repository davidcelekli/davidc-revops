"""Cohort-3 outbound-and-partner lane: twelve companies, one per size-and-motion group, with the four outbound and partner
failure modes planted in data. Determinism, valid jobs and checks, plants and look-alikes per mode, and the audit's
found-or-absent split. Data goes to a temporary folder; no skill is run."""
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

import ext_jobs  # noqa: E402
from ext import send_partner as M, service_catalog as C  # noqa: E402

WIKI = BENCH.parent / "skills/revops-complete-audit/references/wiki"
TEMPLATE = re.compile(r"\{(\w+)\}")


def digest(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def world(slug):
    return json.loads((BENCH / "worlds" / slug / "world.json").read_text(encoding="utf-8"))


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="sp-"))
        cls.out = {}
        for slug in M.COMPANIES:
            w = world(slug)
            before = json.dumps(w, sort_keys=True)
            cls.out[slug] = M.build(w, cls.tmp / slug)
            assert json.dumps(w, sort_keys=True) == before, "the world was changed"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_one_company_per_size_and_motion_group(self):
        cells = [(C.cohort()[s]["size_band"], C.cohort()[s]["motion"]) for s in M.COMPANIES]
        self.assertEqual(len(cells), len(set(cells)))
        self.assertEqual({c[0] for c in cells}, {c["size_band"] for c in C.cohort().values()})
        self.assertEqual({c[1] for c in cells}, {c["motion"] for c in C.cohort().values()})

    def test_same_bytes_twice(self):
        slug = M.COMPANIES[3]
        again = M.build(world(slug), self.tmp / "again")
        self.assertEqual(digest(self.tmp / slug), digest(self.tmp / "again"))
        self.assertEqual(json.dumps(self.out[slug], sort_keys=True), json.dumps(again, sort_keys=True))

    def test_other_companies_get_nothing(self):
        other = next(s for s in C.cohort() if s not in M.COMPANIES)
        self.assertEqual(M.build(world(other), self.tmp / other), {"jobs": [], "checks": []})
        self.assertFalse((self.tmp / other).exists())

    def test_jobs_are_valid_and_their_inputs_exist(self):
        for slug, res in self.out.items():
            self.assertEqual(ext_jobs.validate(res["jobs"]), [], slug)
            for j in res["jobs"]:
                for a in (a for s in j["steps"] for a in s["argv"]):
                    self.assertLessEqual(set(TEMPLATE.findall(a)), {"skills", "data", "run", "out", "as_of"}, a)
                    if a.startswith("{data}/") and "complete-audit" not in a:
                        self.assertTrue((self.tmp / slug / a[len("{data}/"):]).exists(), f"{slug}: {a}")
            self.assertEqual({j["phase"] for j in res["jobs"] if j["skill"] == "complete-audit"}, {5})

    def test_checks_are_well_formed(self):
        for slug, res in self.out.items():
            ids = [c["id"] for c in res["checks"]]
            self.assertEqual(len(ids), len(set(ids)), slug)
            runs = {(j["skill"], j["run"]) for j in res["jobs"]}
            for c in res["checks"]:
                self.assertIn((c["skill"], c["run"]), runs, c["id"])
                if c["expect"].get("hit") is False:
                    self.assertIn("requires", c, c["id"])
                page = re.search(r"wiki: (failure-modes/[a-z0-9-]+\.md)", c.get("note", ""))
                self.assertTrue(page and (WIKI / page.group(1)).is_file(), c["id"])

    def test_plants_and_look_alikes_per_mode(self):
        plants, decoys, where = collections.Counter(), collections.Counter(), collections.defaultdict(set)
        for slug, res in self.out.items():
            for c in res["checks"]:
                if c["skill"] == "complete-audit":
                    continue
                mode = re.search(r"failure-modes/([a-z0-9-]+)\.md", c["note"]).group(1)
                if c["class"] == "recall":
                    plants[mode] += 1
                    where[mode].add(slug)
                else:
                    decoys[mode] += 1
        for mode in M.MODES:
            self.assertGreaterEqual(plants[mode], 8, mode)
            self.assertGreaterEqual(len(where[mode]), 6, mode)
            self.assertGreaterEqual(decoys[mode] * 2, plants[mode], mode)

    def test_audit_finds_nine_and_leaves_three(self):
        for mode in M.MODES:
            found = [s for s, r in self.out.items() for c in r["checks"] if c["id"] == f"ca-{mode}"]
            alike = [s for s, r in self.out.items() for c in r["checks"] if c["id"] == f"ca-{mode}-look-alike"]
            self.assertEqual((len(found), len(alike)), (9, 3), mode)
            self.assertFalse(set(found) & set(alike), mode)
        self.assertEqual(sorted(M.healthy_for(s) for s in M.COMPANIES), sorted(M.MODES * 3))

    def test_profiles_ask_the_questions_the_audit_needs(self):
        for slug in M.COMPANIES:
            for q in ("MKT-Q12", "SDR-Q12", "MKT-Q13", "MKT-Q14", "DDK-Q12"):
                self.assertTrue(C.fits(q, C.cohort()[slug]["wiki_segments"]), (slug, q))

    def test_size_limit(self):
        for slug in M.COMPANIES:
            size = sum(p.stat().st_size for p in (self.tmp / slug).rglob("*") if p.is_file())
            self.assertLess(size, 2.5e6, slug)


if __name__ == "__main__":
    unittest.main()
