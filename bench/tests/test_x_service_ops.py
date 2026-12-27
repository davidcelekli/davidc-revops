"""Cohort-3 service operations lane: hand-worked arithmetic, determinism, size, valid jobs and checks, and a key that has
plants, decoys and hard cases per area. Data goes to a temporary folder; no skill is run."""
import collections
import csv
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
from ext import service_audit as A, service_catalog as C, service_ops as S, service_steps as T  # noqa: E402

WORLDS = ["corbelite", "oddfathom", "vexarbor"]   # JPY; a small company; GBP and USD
WORLDS += [s for s in ("mopsworth",) if (BENCH / "worlds" / s / "world.json").is_file()]   # one whose profile comes from the roster
AREAS = {"billing-collections", "onboarding-support", "complete-audit"}
WIKI = BENCH.parent / "skills/revops-complete-audit/references/wiki"
TEMPLATE = re.compile(r"\{(\w+)\}")


def digest(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="svc-"))
        cls.out = {}
        for slug in WORLDS:
            w = json.loads((BENCH / "worlds" / slug / "world.json").read_text(encoding="utf-8"))
            before = json.dumps(w, sort_keys=True)
            cls.out[slug] = (S.build(w, cls.tmp / slug), cls.tmp / slug, w)
            assert json.dumps(w, sort_keys=True) == before, "the world was changed"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_same_bytes_twice(self):
        slug = "oddfathom"
        res, root, w = self.out[slug]
        again = S.build(w, self.tmp / "again")
        self.assertEqual(digest(root), digest(self.tmp / "again"))
        self.assertEqual(json.dumps(res, sort_keys=True), json.dumps(again, sort_keys=True))

    def test_size_limit(self):
        for slug, (_, root, _) in self.out.items():
            self.assertLess(sum(p.stat().st_size for p in root.rglob("*") if p.is_file()), 2.5e6, slug)

    def test_jobs_are_valid_and_their_inputs_exist(self):
        for slug, (res, root, _) in self.out.items():
            self.assertEqual(ext_jobs.validate(res["jobs"]), [], slug)
            for j in res["jobs"]:
                self.assertTrue(j["run"].startswith("x-svc-"), j["run"])
                for a in (a for s in j["steps"] for a in s["argv"]):
                    self.assertLessEqual(set(TEMPLATE.findall(a)), {"skills", "data", "run", "out", "as_of"}, a)
                    if a.startswith("{data}/") and ("x-svc" in a or a.split("/")[1] in AREAS):
                        self.assertTrue((root / a[len("{data}/"):]).exists(), f"{slug} {j['run']}: {a}")
                    if a.startswith("{skills}/") and a.endswith(".py"):
                        self.assertTrue((BENCH.parent / "skills" / a[len("{skills}/"):]).is_file(), a)

    def test_checks_are_well_formed(self):
        for slug, (res, _, _) in self.out.items():
            ids = [c["id"] for c in res["checks"]]
            self.assertEqual(len(ids), len(set(ids)), slug)
            runs = {(j["skill"], j["run"]) for j in res["jobs"]} | {(s, "main") for s in AREAS}
            for c in res["checks"]:
                self.assertIn((c["skill"], c["run"]), runs, c["id"])
                if c["expect"].get("hit") is False:
                    self.assertIn("requires", c, c["id"])
                if c["locate"]["kind"] == "csv_row" and "value" in c["expect"]:
                    self.assertIn("field", c["locate"], c["id"])

    def test_every_job_is_checked(self):
        for slug, (res, _, _) in self.out.items():
            seen = {(c["skill"], c["run"]) for c in res["checks"]}
            self.assertEqual([j["run"] for j in res["jobs"] if (j["skill"], j["run"]) not in seen], [], slug)

    def test_plants_decoys_and_hard_cases(self):
        for slug, (res, _, _) in self.out.items():
            for s in AREAS:
                mine = [c for c in res["checks"] if c["skill"] == s]
                by = collections.Counter(c["class"] for c in mine)
                self.assertGreaterEqual(by["recall"], 6, (slug, s))
                self.assertGreaterEqual(by["decoy"], 6, (slug, s))
                self.assertTrue(any(c.get("hard") for c in mine), (slug, s))

    def test_pages_named_exist(self):
        for _, (res, _, _) in self.out.items():
            for c in res["checks"]:
                for page in re.findall(r"(?:failure-modes|metrics|areas|templates)/[a-z0-9-]+\.md", json.dumps(c)):
                    self.assertTrue((WIKI / page).is_file(), f"{c['id']}: {page}")

    def test_coverage_constant_matches_the_checks(self):
        made = collections.defaultdict(set)
        for _, (res, _, _) in self.out.items():
            for c in res["checks"]:
                for page in re.findall(r"(?:failure-modes|metrics|areas|connective|templates|segments)/[a-z0-9-]+\.md", json.dumps(c).replace("\\\\.", ".")):
                    made[page].add(c["finding_type"])
        self.assertEqual(sorted(set(made) - set(S.WIKI_COVERED)), [])
        for page, types in S.DATA_PAGES.items():
            self.assertTrue(made[page] & set(types), page)

    def test_ageing_key_adds_up_from_the_files(self):
        """Open receivables worked out again from the written invoices, credits and payments."""
        def amount(t):
            whole, frac = re.fullmatch(r"(.*?)(?:[.,](\d{2}))?", re.sub(r"[^\d.,-]", "", t)).groups()
            return float(re.sub(r"[.,]", "", whole) + "." + (frac or "0"))

        def rows(root, name):
            with open(root / "billing-collections" / name, encoding="utf-8", newline="") as fh:
                return list(csv.DictReader(fh))

        for slug, (res, root, _) in self.out.items():
            want = {c["id"].split("-")[-1]: c["expect"]["value"] for c in res["checks"]
                    if c["finding_type"] == "ar_total" and c["run"] == "main"}
            taken = collections.Counter()
            for p in rows(root, "payments.csv"):
                taken[p["invoice_id"]] += amount(p["amount"])
            listed = rows(root, "invoices.csv")
            amounts = collections.defaultdict(set)
            for i in listed:
                amounts[i["invoice_id"]].add(i["amount"])
            # one id with two different amounts is unreadable as a balance: documented as left out and reported
            invoices = {i["invoice_id"]: i for i in listed if len(amounts[i["invoice_id"]]) == 1}
            for i in invoices.values():
                if i["type"] == "credit note":
                    taken[i["credits_invoice_id"]] += abs(amount(i["amount"]))
            got = collections.Counter()
            for k, i in invoices.items():
                if i["type"] == "invoice" and i["status"].lower() not in ("paid", "void", "voided", "draft", "written off", "uncollectible"):
                    got[i["currency"]] += max(0, amount(i["amount"]) - taken[k])
            self.assertTrue(want, slug)
            for cur, v in want.items():
                self.assertAlmostEqual(got[cur], v, delta=0.005 * v, msg=f"{slug} {cur}")


class WikiCoverage(unittest.TestCase):
    """The whole wiki, from the roster alone: no world is needed to know who is asked what."""

    def test_every_failure_mode_twice_with_a_look_alike(self):
        pages = {p.stem for p in (WIKI / "failure-modes").glob("*.md")}
        self.assertEqual(set(C.ANSWERS), pages)
        size = lambda slug: next((s for s in C.AXES["size"] if s in C.cohort()[slug]["wiki_segments"]), "")  # noqa: E731
        for m in sorted(pages):
            sick = [c for c, p in C.cohort_plan().items() if m in p["sick"]]
            self.assertGreaterEqual(len(sick), 2, m)
            self.assertGreaterEqual(len({size(c) for c in sick}), 2, m)
            self.assertTrue(any(m in p["well"] for p in C.cohort_plan().values()), m)
            if m in C.ELSEWHERE:
                self.assertEqual(len({C.questions()[C.cohort_plan()[c]["sick"][m][0]]["stage"] for c in sick}), 2, m)

    def test_answers_fit_their_questions(self):
        for m, (q, *_) in [*C.ANSWERS.items(), *C.ELSEWHERE.items()]:
            self.assertIn(m, C.questions()[q]["listens"], q)
        for slug, p in C.cohort_plan().items():
            asked = [q for q, _ in [*p["sick"].values(), *p["well"].values()]]
            self.assertEqual(len(asked), len(set(asked)), slug)
            self.assertFalse(set(p["sick"]) & set(p["well"]), slug)
            self.assertEqual({C.questions()[q]["stage"] for q, _ in p["sick"].values()}, set(range(1, 7)), slug)
            for q in asked:
                self.assertTrue(C.fits(q, C.cohort()[slug]["wiki_segments"]), (slug, q))

    def test_every_area_topic_template_and_segment(self):
        # A page bench/wiki_map.json marks not_testable, with its reason, is exempt (wiki_coverage.py checks the reason).
        mapped = json.loads((Path(__file__).resolve().parents[1] / "wiki_map.json").read_text())
        mapped = mapped.get("pages", mapped)
        for folder in ("failure-modes", "areas", "connective", "templates", "segments"):
            for p in (WIKI / folder).glob("*.md"):
                key = f"{folder}/{p.name}"
                if mapped.get(key, {}).get("status") == "not_testable" and mapped[key].get("reason"):
                    continue
                self.assertTrue(S.WIKI_COVERED.get(key), key)
        scored = {a for slug in C.cohort() for a in A.maturity_of(slug, __import__("random").Random(1))}
        self.assertEqual(scored, set(C.AREAS))

    def test_pages_listed_exist(self):
        for page in S.WIKI_COVERED:
            self.assertTrue((WIKI / page).is_file(), page)


class Arithmetic(unittest.TestCase):
    def test_business_days(self):
        fri = cm.day("2026-11-27")
        self.assertEqual(cm.iso(S.add_bdays(fri, 1)), "2026-11-30")
        self.assertEqual(S.bdays_between(fri, cm.day("2026-11-30")), 1)

    def test_steps(self):
        d = Path(tempfile.mkdtemp(prefix="svc-steps-"))
        try:
            (d / "p.json").write_text(json.dumps({"changes": [{"change_id": "C1"}, {"change_id": "C2", "needs_confirmation": True}]}))
            T.approve(str(d / "p.json"), str(d / "a.json"), "Lead")
            doc = json.loads((d / "a.json").read_text())
            self.assertEqual([(c["approved"], c.get("confirmed")) for c in doc["changes"]], [(True, None), (True, True)])
            (d / "x.csv").write_text("Id,Amt\n1,5\n2,6\n")
            (d / "y.csv").write_text("Id,Amt\n1,5\n2,7\n")
            (d / "c.json").write_text(json.dumps({"columns": {"Id": "id", "Amt": "amount"}}))
            T.diff(str(d / "x.csv"), str(d / "y.csv"), str(d / "c.json"), str(d / "o.json"))
            self.assertEqual(json.loads((d / "o.json").read_text())["changes"], [{"record": "2", "field": "amount", "before": "6", "after": "7"}])
            (d / "i.csv").write_text("check,record_id,fingerprint\nstale,O1,f1\nstale,O2,f2\n")
            T.decide(str(d / "i.csv"), str(d / "d.csv"), "stale=O2")
            self.assertEqual([r["fingerprint"] for r in csv.DictReader((d / "d.csv").read_text().splitlines())], ["f2"])
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
