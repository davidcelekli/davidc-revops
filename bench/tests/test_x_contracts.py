"""Cohort-3 contract families: the arithmetic behind the answer key, the paginator and determinism.

Sums are checked against hand-worked figures, or by adding up days and months a second way, not by calling the same
function twice. The documents are built for one existing world.
"""
import json
import random
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
for p in (BENCH / "gen", BENCH):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import adapter  # noqa: E402
import ext  # noqa: E402
import validate  # noqa: E402
from common import add_months, day, iso  # noqa: E402
from ext import _paper as P  # noqa: E402
from ext import contracts as C  # noqa: E402
from ext import downstream as D  # noqa: E402

SCHEMA = json.loads((BENCH / "schema" / "key.v1.json").read_text(encoding="utf-8"))
WORLDS = ["glasswen", "harrowgate", "marrowstack", "pallisade"]


def world(slug):
    return json.loads((BENCH / "worlds" / slug / "world.json").read_text(encoding="utf-8"))


def order(key="order1", start="2025-01-01", months=12, annual=12000, billing=("annual", "advance"), **kw):
    s = day(start)
    d = {"key": key, "kind": "order", "start": s, "end": add_months(s, months) - 1, "term": months, "product": "Core", "lines": [],
         "periods": [{"start": s, "end": add_months(s, months) - 1, "annual": annual, "months": months, "fee": annual * months // 12}],
         "billing": billing, "net_days": 30, "free_months": 0, "cap": None, "escalator": None, "relation": None, "changes": [],
         "renewal": {"auto": True, "months": 12, "notice": 60, "unit": "days"}}
    return {**d, **kw}


def days(segs):
    return [(iso(d), v) for d, v in C.arr_timeline({"segments": segs})]


class Arithmetic(unittest.TestCase):
    def test_odd_periods(self):
        periods = C.periods_of("odd", day("2025-02-01"), 100, 240)
        self.assertEqual([p["months"] for p in periods], [6, 12, 12, 6])
        self.assertEqual(iso(periods[0]["start"]), "2025-02-01")
        self.assertEqual(iso(periods[-1]["end"]), "2028-01-31")
        for a, b in zip(periods, periods[1:]):
            self.assertEqual(a["end"] + 1, b["start"])
        self.assertEqual(sum(p["fee"] for p in periods), sum(p["qty"] * 240 * p["months"] / 12 for p in periods))

    def test_replacement_swaps(self):
        a = order(months=24)
        b = order("order2", "2025-07-01", 12, 30000, relation={"slot": "replaces_whole", "prev": "order1"})
        segs = C.segments({"docs": [a, b]})
        self.assertEqual(days(segs), [("2025-01-01", 12000), ("2025-07-01", 30000), ("2026-07-01", 0)])

    def test_part_replacement_takes_only_the_named_line(self):
        a = order(months=24, lines=[{"name": "Core", "annual": 8000}, {"name": "Extra", "annual": 4000}])
        b = order("order2", "2025-07-01", 12, 9000, relation={"slot": "replaces_part", "prev": "order1", "items": "Extra"})
        self.assertEqual(days(C.segments({"docs": [a, b]})), [("2025-01-01", 12000), ("2025-07-01", 17000), ("2026-07-01", 8000), ("2027-01-01", 0)])

    def test_side_by_side_adds(self):
        b = order("order2", "2025-07-01", 12, 5000, relation={"slot": "negated_replacement", "prev": "order1"})
        self.assertEqual(days(C.segments({"docs": [order(), b]})), [("2025-01-01", 12000), ("2025-07-01", 17000), ("2026-01-01", 5000), ("2026-07-01", 0)])

    def test_price_change_moves_arr_and_swaps_nothing(self):
        a = {"key": "reprice", "kind": "amendment", "start": day("2026-01-01"), "relation": {"slot": "partial_supersede_pricing_only", "prev": "order"},
             "changes": [{"what": "price", "value": {"annual": 9600}}]}
        o = order("order", months=24)
        fam = {"docs": [o, a]}
        fam.update(segments=C.segments(fam), effective=C.effective_terms(fam))
        self.assertEqual(days(fam["segments"]), [("2025-01-01", 12000), ("2026-01-01", 9600), ("2027-01-01", 0)])
        self.assertEqual([v["amount"] for v in C.order_invoices(fam, o)], [12000, 9600])
        self.assertIsNone(fam["effective"]["order"]["replaced_on"])

    def test_unsigned_and_foreign_papers_change_nothing(self):
        for void in ("unsigned", "other customer"):
            a = {"key": "draft", "kind": "amendment", "void": void, "start": day("2025-06-01"), "relation": {"slot": "amends", "prev": "order"},
                 "changes": [{"what": "net_days", "value": 75}]}
            self.assertEqual(C.effective_terms({"docs": [order("order"), a]})["order"]["net_days"], 30)
            self.assertEqual(C.effective_terms({"docs": [order("order"), {**a, "void": None}]})["order"]["net_days"], 75)

    def test_rolling_order_has_no_end(self):
        o = order("order1", months=40, evergreen=True, billing=("monthly", "arrears"))
        fam = {"docs": [o], "segments": C.segments({"docs": [o]})}
        self.assertEqual([(iso(d), v) for d, v in C.arr_timeline(fam)], [("2025-01-01", 12000)])
        self.assertIsNone(C.effective_terms(fam)["order1"]["notice_deadline"])
        self.assertEqual([v["amount"] for v in C.order_invoices({**fam, "effective": C.effective_terms(fam)}, o, upto=day("2025-04-01"))], [1000] * 3)

    def test_notice_deadline(self):
        t = {"renewal": {"auto": True, "notice": 60, "unit": "days"}, "replaced_on": None, "end": day("2026-12-31")}
        self.assertEqual(iso(C.notice_deadline(t)), "2026-11-02")
        t["renewal"].update(notice=3, unit="months")
        self.assertEqual(iso(C.notice_deadline(t)), "2026-10-01")
        t["renewal"].update(unit="business_days")
        self.assertIsNone(C.notice_deadline(t))

    def test_invoice_schedules(self):
        def run(billing, months=12, **kw):
            o = order(months=months, billing=billing, **kw)
            return [(iso(v["date"]), v["amount"]) for v in C.invoice_schedule(o, C.segments({"docs": [o]}))]
        self.assertEqual(run(("quarterly", "advance")), [("2025-01-01", 3000), ("2025-04-01", 3000), ("2025-07-01", 3000), ("2025-10-01", 3000)])
        self.assertEqual(run(("semiannual", "advance")), [("2025-01-01", 6000), ("2025-07-01", 6000)])
        self.assertEqual(run(("monthly", "arrears"))[0], ("2025-02-01", 1000))
        self.assertEqual(len(run(("monthly", "arrears"))), 12)
        self.assertEqual(run(("upfront", "advance"), 24), [("2025-01-01", 24000)])
        self.assertEqual(run(("annual", "advance"), 12, free_months=3), [("2025-01-01", 9000)])

    def test_added_seats_are_billed_from_their_start(self):
        o = order("order", months=24)
        a = {"key": "amd1", "kind": "amendment", "start": day("2025-08-01"), "relation": {"slot": "amends", "prev": "order"},
             "changes": [{"what": "add", "value": 2400}], "add": {"start": day("2025-08-01"), "annual": 2400}}
        fam = {"docs": [o, a]}
        fam.update(segments=C.segments(fam), effective=C.effective_terms(fam))
        got = [(iso(v["date"]), v["amount"]) for v in C.order_invoices(fam, o)]
        self.assertEqual(got, [("2025-01-01", 12000), ("2025-08-01", 2400), ("2026-01-01", 12000), ("2026-08-01", 1000)])

    def test_required_approver(self):
        self.assertEqual(D.required(10, 0, 12, [])[0], "none")
        self.assertEqual(D.required(10, 0, 12, ["escrow"])[0], "Manager")
        self.assertEqual(D.required(20, 0, 12, ["mfn"])[0], "VP Sales")
        self.assertEqual(D.required(8, 3, 12, ["free_months"])[0], "CFO")  # the method's own example: 31% effective


class Families(unittest.TestCase):
    def test_sums_agree_across_the_model(self):
        for slug in WORLDS:
            ctx, fams = C.families(world(slug))
            self.assertTrue(4 <= len(fams) <= 6)
            self.assertEqual(len({f["account_id"] for f in fams}), len(fams))
            for fam in fams:
                with self.subTest(slug=slug, fam=fam["id"], story=fam["story"]):
                    for d in C.order_docs(fam):
                        free = d["periods"][0]["annual"] // 12 * d["free_months"]
                        by_month = sum(next(p["annual"] for p in d["periods"] if p["start"] <= add_months(d["start"], m) <= p["end"]) / 12
                                       for m in range(d["term"]))
                        if d.get("evergreen"):
                            self.assertEqual(d["tcv"], d["periods"][0]["annual"])
                            continue
                        self.assertAlmostEqual(d["tcv"], by_month - free + d["one_time"], delta=1)
                        self.assertEqual(add_months(d["start"], d["term"]) - 1, d["end"])
                        if d["lines"]:
                            self.assertEqual(sum(x["annual"] for x in d["lines"]), d["periods"][0]["annual"])
                        if not fam["docs"][-1]["changes"] and not any((x.get("relation") or {}).get("slot", "").startswith("replaces") for x in fam["docs"]):
                            self.assertAlmostEqual(sum(v["amount"] for v in C.invoice_schedule(d, fam["segments"])), d["recurring"], delta=1)
                    if fam["story"] != "evergreen":
                        self.assertEqual(fam["arr"][-1][1], 0)
                    for d in fam["docs"]:
                        if d["kind"] == "sow":
                            self.assertEqual(sum(m["amount"] for m in d["milestones"]), d["fee"])


class Wording(unittest.TestCase):
    def test_sentences(self):
        self.assertEqual(P.sentences("Term: 12 months\nStart: 1 May 2026"), ["Term: 12 months", "Start: 1 May 2026"])
        self.assertEqual(len(P.sentences("It ends on 1 May 2026. Nothing follows.")), 2)

    def test_split(self):
        w = P.Wording()
        for slot in ("replaces_whole", "auto_renew"):
            dev = {v["id"] for v in w.variants(slot, "dev")}
            held = {v["id"] for v in w.variants(slot, "held")}
            self.assertTrue(dev and held)
            self.assertFalse(dev & held)

    def test_party_names(self):
        blocks = [{"text": "The Provider bills the Buyer. Vendor may not."}]
        self.assertEqual(C.party_names(blocks, [], "Acme", "Bolt"), 'In this document, "Vendor" and "Provider" all mean Acme.')


class Documents(unittest.TestCase):
    """One company written twice."""

    @classmethod
    def setUpClass(cls):
        cls.dirs = [Path(tempfile.mkdtemp()) for _ in range(2)]
        cls.res = []
        for d in cls.dirs:
            checks = ext.build(world("glasswen"), d, modules=("contracts", "downstream"))
            cls.res.append({"checks": checks, "jobs": json.loads((d / "ext_jobs.json").read_text(encoding="utf-8"))})

    @classmethod
    def tearDownClass(cls):
        for d in cls.dirs:
            shutil.rmtree(d, ignore_errors=True)

    def test_same_bytes_twice(self):
        self.assertEqual(json.dumps(self.res[0]), json.dumps(self.res[1]))
        a, b = ({p.relative_to(d): p.read_bytes() for p in d.rglob("*") if p.is_file()} for d in self.dirs)
        self.assertEqual(a.keys(), b.keys())
        self.assertEqual([str(k) for k in a if a[k] != b[k]], [])

    def test_checks_are_well_formed(self):
        runs = {(j["skill"], j["run"]) for j in self.res[0]["jobs"]}
        ids = [c["id"] for c in self.res[0]["checks"]]
        self.assertEqual(len(ids), len(set(ids)))
        for c in self.res[0]["checks"]:
            self.assertIn((c["skill"], c["run"]), runs)
            if c["expect"].get("hit") is False:
                self.assertIn("requires", c, c["id"])
            # the company's tags are added later, by export_all.py
            self.assertEqual([e for e in validate.validate({"tags": {}, **c}, {"$defs": SCHEMA["$defs"], "$ref": "#/$defs/check"}) if not e.startswith("/tags")], [])

    def test_claims_quote_the_page_they_name(self):
        """True claims quote words that the laid-out page holds; false ones break the page, the quote or the value."""
        ctx, fams = C.families(world("glasswen"))
        w, seq, seen = P.Wording(), 0, 0
        for fam in fams:
            pairs = C.compose(world("glasswen"), ctx, fam, w, seq)
            seq += len(pairs)
            for paper, doc in pairs:
                if doc["format"] != "pdf":
                    continue
                blocks = [P.normalise(b, "pdf") for b in doc["blocks"] if b["redline"] != "deleted"]
                spec = P.pdf_spec({**doc, "blocks": blocks}, P.lay_out(blocks, "pdf"))
                pages = [" ".join(" ".join(r["text"] for r in p["runs"]).split()) for p in spec["pages"]]
                claims = json.loads((self.dirs[0] / C.FOLDER / fam["id"] / f"{paper.d['key']}.claims.json").read_text())["claims"]
                for c in claims:
                    there = " ".join(c["quote"].split()) in pages[c["page"] - 1]
                    kind = c["id"].split("-")[0]
                    if kind in ("true", "wrongvalue", "negated"):
                        self.assertTrue(there, c)
                        seen += 1
                    elif kind == "alteredquote":
                        self.assertFalse(there, c)
        self.assertGreater(seen, 5)


class KeyCanFail(unittest.TestCase):
    """The "never a wrong value" checks pass when nothing is found, so show that each one fails on the output it is meant to catch."""

    @classmethod
    def setUpClass(cls):
        cls.checks = []
        for slug in WORLDS:
            ctx, fams = C.families(world(slug))
            w, seq, c = P.Wording(), 0, C.Checks()
            for fam in fams:
                pairs = C.compose(world(slug), ctx, fam, w, seq)
                seq += len(pairs)
                for paper, doc in pairs:
                    layout = P.lay_out([P.normalise(b, "pdf") if doc["format"] == "pdf" else b for b in doc["blocks"]], "pdf")
                    doc.update(where=layout["where"], rows_at=layout["rows"], n_pages=len(layout["pages"]))
                    C.document_checks(paper, doc, c)
                C.family_checks(fam, [p for p, _ in pairs], c)
            cls.checks += [{**x, "slug": slug} for x in c.out]

    def passes(self, check, output):
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "co" / check["skill"] / check["run"]
            run.mkdir(parents=True)
            (run / "run.json").write_text(json.dumps({"exit_code": 0, "timed_out": False, "skipped": False, "steps": []}))
            (run / check["output_file"]).write_text(json.dumps(output))
            got = adapter.evaluate_check(check, d, "co")
            self.assertTrue(got["ran"], (check["id"], got))
            return got["hit"] == check["expect"].get("hit", True)

    def of(self, finding):
        found = [c for c in self.checks if c["finding_type"] == finding]
        self.assertTrue(found, finding)
        return found

    def test_distractor(self):
        for c in self.of("x_contract_distractor"):
            for part in c["locate"]["of"]:
                m = part["match"]
                field = {"money": "net_price", "percent": "discount"}[m["type"]]  # the type names fields.json uses
                value = f"{m['value']:.2f}" if m["type"] == "money" else m["value"]
                bad = {"name": field, "type": m["type"], "status": "found", "value": value, "confidence": "pattern"}
                self.assertFalse(self.passes(c, {"fields": [bad]}), c["id"])
                self.assertTrue(self.passes(c, {"fields": [{**bad, "confidence": "weak"}]}), c["id"])

    def test_combine(self):
        for c in self.of("x_contract_combine_no_wrong_value"):
            name = c["locate"]["match"]["name"]
            right = c["note"].split("other than ")[1].split(" is wrong")[0]
            right = json.loads(right) if name != "payment_terms" else right
            if name == "arr":  # money is written with cents
                self.assertTrue(self.passes(c, {"fields": [{"name": name, "amended": {"value": f"{right}.00"}}]}), c["id"])
            wrong = (not right) if isinstance(right, bool) else "Net 10" if isinstance(right, str) else right + 1
            for value, ok in ((right, True), (wrong, False)):
                self.assertEqual(self.passes(c, {"fields": [{"name": name, "amended": {"value": value}}]}), ok, (c["id"], value))

    def test_every_changed_family_has_its_combine_checks(self):
        kinds = {}
        for c in self.checks:
            if "-family" in c["run"]:
                kinds.setdefault((c["slug"], c["run"]), set()).add(c["finding_type"])
        self.assertTrue(kinds)
        for where, got in kinds.items():
            self.assertTrue({"x_contract_combine_unchanged", "x_contract_combine_no_false_change", "x_contract_combine_effective"} <= got, where)
            self.assertTrue(got & {"x_contract_combine", "x_contract_combine_stretch"}, where)

    def test_replacement_and_invented_fields(self):
        for c in self.of("x_contract_no_false_replacement"):
            self.assertFalse(self.passes(c, {"terms": {"known": [{"term": "replaces_earlier_paper", "text": "x"}]}}))
            self.assertTrue(self.passes(c, {"terms": {"known": []}}))
        for c in self.of("x_contract_not_invented"):
            blank = [{"name": f, "status": "not found"} for f in C.FIELDS]
            self.assertTrue(self.passes(c, {"fields": blank}))
            first = c["note"].split("not stated: ")[1].split(",")[0].split(";")[0]
            self.assertFalse(self.passes(c, {"fields": [{"name": f["name"], "status": "found", "confidence": "pattern", "value": 1} if f["name"] == first else f
                                                        for f in blank]}))


class WordingSplit(unittest.TestCase):
    """No paper carries words that only the other set has."""

    def test_no_leak(self):
        sets = set()
        for slug in WORLDS:
            ctx, fams = C.families(world(slug))
            sets.add(ctx["set"])
            w, seq = P.Wording(), 0
            for fam in fams:
                pairs = C.compose(world(slug), ctx, fam, w, seq)
                seq += len(pairs)
                for paper, doc in pairs:
                    self.assertEqual(C.leaks(doc, w, ctx["set"]), [], paper.id)
                    self.assertTrue(C.leaks(doc, w, {"dev": "held", "held": "dev"}[ctx["set"]]), paper.id)  # the detector does find phrases
        self.assertEqual(sets, {"dev", "held"})

    def test_roster_parity(self):
        roster = json.loads((BENCH / "roster.json").read_text(encoding="utf-8"))["companies"]
        slugs = [c["slug"] for c in roster if c.get("cohort") == 3]
        self.assertEqual([C.cohort_index(s) for s in slugs], list(range(len(slugs))))


class Paginator(unittest.TestCase):
    def blocks(self, n):
        out = [P.heading("Order", 1, toc=False, id="title"), P.contents()]
        for i in range(n):
            out += [P.heading(f"{i + 1}. Clause"), P.para("Boilerplate text goes on and on. " * 25, f"b{i}", flow=True), P.para(f"Fee number {i} is due.", f"k{i}")]
        rows = [["Period", "Fees"]] + [[f"Period {i}", f"USD {i},000.00"] for i in range(1, 60)]
        return out + [P.table(rows, "t", repeat_header=True)]

    def test_flow(self):
        got = P.lay_out(self.blocks(12), "pdf")
        self.assertGreater(len(got["pages"]), 3)
        pages = [got["where"][f"k{i}"] for i in range(12)]
        self.assertEqual(pages, sorted(pages))
        self.assertGreater(len(set(got["rows"]["t"])), 1)  # the table breaks over a page
        self.assertEqual(len(got["rows"]["t"]), 60)


class WrongValues(unittest.TestCase):
    def test_a_made_up_wrong_value_is_never_the_true_one(self):
        rng = random.Random(1)
        for field, value in (("payment_terms", "Net 75"), ("payment_terms", "Net 30"), ("billing_frequency", ["monthly", "advance"]),
                             ("billing_frequency", ["annual", "arrears"]), ("notice_period", "60 days"), ("term_length", 12)):
            wrong = C.wrong_value(field, value, rng)
            self.assertNotEqual(C.claim_value(field, value, "USD") if isinstance(value, list) else value, wrong)


if __name__ == "__main__":
    unittest.main()
