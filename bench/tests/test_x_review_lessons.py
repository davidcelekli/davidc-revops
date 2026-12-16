"""The key of the review lessons: figures worked out a second time from the written files, and what is built for every cohort 3
company. No skill is run here."""
import csv
import hashlib
import json
import re
import sys
import tempfile
import time
import unittest
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import median

BENCH = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BENCH / "gen"), str(BENCH)]

import adapter  # noqa: E402
import ext  # noqa: E402
import ext_jobs  # noqa: E402
import validate  # noqa: E402
from ext import review_lessons as rl  # noqa: E402

SCHEMA = json.loads((BENCH / "schema" / "key.v1.json").read_text(encoding="utf-8"))
WIKI_DIR = BENCH.parent / "skills" / "revops-complete-audit" / "references" / "wiki"
COHORT = [c for c in json.loads((BENCH / "roster.json").read_text(encoding="utf-8"))["companies"] if c.get("cohort") == 3]
SLUGS = [c["slug"] for c in COHORT]


def world(slug):
    return json.loads((BENCH / "worlds" / slug / "world.json").read_text(encoding="utf-8"))


def digest(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(folder).rglob("*")) if p.is_file()}


def rows(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return [{k.lower().replace(" ", "_"): v for k, v in r.items()} for r in csv.DictReader(fh)]


def when(text, order):
    """A date as this company writes it, read with nothing but the standard library."""
    return datetime.strptime(text, {"mdy": "%m/%d/%Y", "dmy": "%d/%m/%Y"}[order] + (" %H:%M" if " " in text else ""))


def office_hours(a, b):
    """Whole hours between nine and five on weekdays, counted one by one."""
    n = 0
    while a < b:
        n += a.weekday() < 5 and 9 <= a.hour < 17
        a += timedelta(hours=1)
    return n


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root, cls.checks, cls.jobs = Path(cls.tmp.name), {}, {}
        t = time.process_time()  # not the clock on the wall: other work on the machine is no fault of the module
        for slug in SLUGS:
            (cls.root / slug).mkdir()
            cls.checks[slug] = ext.build(world(slug), cls.root / slug, modules=("review_lessons",))
            cls.jobs[slug] = json.loads((cls.root / slug / "ext_jobs.json").read_text(encoding="utf-8"))
        cls.seconds = time.process_time() - t
        cls.text = {slug: {p: p.read_text(encoding="utf-8") for p in (cls.root / slug).rglob("*") if p.is_file()} for slug in SLUGS}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def cases(self, skill, run):
        """(slug, folder of input files, {tag: check}) for every company whose turn it is."""
        found = 0
        for slug in SLUGS:
            d = self.root / slug / f"{skill}-x" / rl.SUB / run
            if d.is_dir():
                found += 1
                mine = {c["id"].split(f"-Xrev-les-{c['finding_type'][4:].replace('_', '-')}-{run}-")[1]: c for c in self.checks[slug] if c["skill"] == skill and c["run"] == rl.RUN + run}
                with self.subTest(slug=slug, run=run):
                    yield slug, d, mine
        self.assertGreater(found, 5, (skill, run))

    def order(self, slug):
        return "mdy" if world(slug)["company"]["home_currency"] == "USD" else "dmy"

    def near(self, check, value):
        self.assertAlmostEqual(check["expect"]["value"], value, delta=max(1e-4, abs(value) * 0.004))

    # ---- the figures, a second time, from the files

    def test_desk_order(self):
        for slug, d, c in self.cases("deal-desk", "order"):
            o = self.order(slug)
            closed = {r["deal_id"]: when(r["close_date"], o) for r in rows(d / "deals.csv")}
            log = rows(d / "approval_requests.csv")
            self.near(c["approved"], sum(when(r["decided_at"], o).date() <= closed[r["deal_id"]].date() for r in log))
            first = {}
            for r in sorted(rows(d / "booking_checks.csv"), key=lambda r: when(r["submitted_at"], o)):
                first.setdefault(r["deal_id"], r["result"])
            self.near(c["booked"], sum(v == "Approved" for v in first.values()))
            self.near(c["turnaround"], median(office_hours(when(r["created_at"], o), when(r["ready_at"], o)) for r in rows(d / "quotes.csv")))
            # the trap: nothing in the small files shows the order, the deals file does, and the other order is a valid date too
            small = [r[k] for f, ks in (("approval_requests", ("requested_at", "decided_at")), ("booking_checks", ("submitted_at",)), ("quotes", ("created_at", "ready_at", "sent_at"))) for r in rows(d / f"{f}.csv") for k in ks]
            self.assertTrue(all(int(x[:2]) < 13 and int(x[3:5]) < 13 for x in small))
            self.assertTrue(any(max(int(r["close_date"][:2]), int(r["close_date"][3:5])) > 12 for r in rows(d / "deals.csv")))
            self.assertNotEqual(c["approved"]["expect"]["value"], sum(when(r["decided_at"], {"mdy": "dmy", "dmy": "mdy"}[o]) <= closed[r["deal_id"]] for r in log))

    def test_billing_order(self):
        for slug, d, c in self.cases("billing-collections", "order"):
            paid = Counter()
            for r in rows(d / "payments.csv"):
                paid[r["invoice_id"]] += float(r["amount"])
                self.assertLessEqual(when(r["payment_date"], self.order(slug)).date(), date(2026, 11, 30))
            self.near(c["open"], sum(float(r["amount"]) - paid[r["invoice_id"]] for r in rows(d / "invoices.csv")))

    def test_fees_left_of_a_contract(self):
        for run in ("fee-words", "no-type-column"):
            for slug, d, c in self.cases("billing-collections", run):
                left = 0
                inv = rows(d / "invoices.csv")
                for k in rows(d / "contracts.csv"):
                    a, b = (date.fromisoformat(k[x]) for x in ("start_date", "end_date"))
                    total = round((b - a).days / 365.25) * float(k["annual_value"])  # two whole years
                    left += total - max(float(r["amount"]) for r in inv if r["contract_id"] == k["contract_id"])
                self.near(c["rpo"], left + float(rows(d / "finance.csv")[0]["deferred_revenue"]))

    def test_attainment(self):
        for run in ("one-slip", "odd-date"):
            for slug, d, c in self.cases("quota-capacity", run):
                quota = {r["rep"]: float(r["quota"]) for r in rows(d / "roster.csv")}
                got = Counter()
                for r in rows(d / "bookings.csv"):
                    got[r["rep"]] += float(r["amount"])
                for tag, x in c.items():
                    rep = x["locate"]["match"]["rep"]
                    self.near(x, got[rep] / quota[rep])
                    mine = [when(r["close_date"], self.order(slug)).date() for r in rows(d / "bookings.csv") if r["rep"] == rep]
                    self.assertTrue(all(date(2025, 12, 1) <= x <= date(2026, 11, 30) for x in mine))

    def test_split_file_has_no_majority(self):
        for _, d, _c in self.cases("quota-capacity", "split"):
            n = Counter("dmy" if int(r["close_date"][:2]) > 12 else "mdy" if int(r["close_date"][3:5]) > 12 else "both" for r in rows(d / "bookings.csv"))
            self.assertEqual(n["dmy"], n["mdy"])
            self.assertGreater(n["both"], n["dmy"])

    def test_lead_steps(self):
        day = lambda s: date.fromisoformat(s[:10])  # noqa: E731
        for run, step, a, b, tag in (("untimed", "SAL->SQL", "accepted_at", "sql_at", "same-day"), ("untimed-sal", "MQL->SAL", "mql_at", "accepted_at", "same-day")):
            for _, d, c in self.cases("lead-lifecycle", run):
                base = [r for r in rows(d / "leads.csv") if r[a]]
                k = sum(bool(r[b]) and 0 <= (day(r[b]) - day(r[a])).days <= 90 for r in base)
                self.near(c[f"{tag}-n"], len(base))
                self.near(c[f"{tag}-rate"], k / len(base))
                self.assertEqual(c[f"{tag}-rate"]["locate"]["match"]["step"], step)
                self.assertTrue(0 < k < len(base))

    def test_content_share(self):
        for run in ("joined", "two-forms"):
            for _, d, c in self.cases("win-loss", run):
                deals = {r["opportunity_id"]: r for r in rows(d / "opportunities.csv")}
                used = {r["opportunity_id"][:15] for r in rows(d / "content_opens.csv") if r["content_id"] == "CARD"}
                self.assertLessEqual(used, set(deals))
                self.near(c["share"], len(used) / len(deals))

    def test_coverage(self):
        for _, d, c in self.cases("pipeline-forecast", "joined"):
            deals = {r["opportunity_id"]: r for r in rows(d / "opportunities.csv")}
            cohort = defaultdict(list)
            for s in rows(d / "snapshots.csv"):
                cohort[s["snapshot_date"]].append((float(s["amount"]), deals[s["opportunity_id"]]["status"] == "won"))
            self.assertEqual(len(cohort), 3)
            shares = [sum(a for a, won in x if won) / sum(a for a, _ in x) for x in cohort.values()]
            self.near(c["coverage"], round(1 / (sum(shares) / 3), 2))

    def test_lost_renewals(self):
        for _, d, c in self.cases("renewals", "stage-words"):
            stages = [r["stage"] for r in rows(d / "opportunities.csv")]
            self.near(c["lost"], sum(s in rl.LOST for s in stages))
            self.assertEqual(sum(s in rl.WON for s in stages), 3)

    def test_record_ids(self):
        # the suffix of a published example: a 15-character ID and the three characters that make it 18
        short, full = rl.sf18(7, "Lx")
        self.assertEqual((len(short), len(full), full[:15]), (15, 18, short))
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ012345"
        for k in range(3):
            self.assertEqual(f"{letters.index(full[15 + k]):05b}"[::-1], "".join("1" if ch.isupper() else "0" for ch in short[5 * k:5 * k + 5]))
        self.assertEqual(len({rl.sf18(i, "Lx")[0].lower() for i in range(200)}), 200)

    # ---- what is asked

    def test_size_and_speed(self):
        n = [len(c) for c in self.checks.values()]
        self.assertEqual(len(n), 50)
        self.assertTrue(60 <= min(n) and max(n) <= 120, (min(n), max(n)))
        self.assertLess(self.seconds, 60)

    def test_same_bytes_twice_and_world_untouched(self):
        for slug in SLUGS[::12]:
            w = world(slug)
            before = json.dumps(w, sort_keys=True)
            with tempfile.TemporaryDirectory() as a:
                again = ext.build(w, a, modules=("review_lessons",))
                self.assertEqual(digest(a), digest(self.root / slug))
            self.assertEqual(again, self.checks[slug])
            self.assertEqual(json.dumps(w, sort_keys=True), before)

    def test_beside_the_other_modules(self):
        """Same files and checks from everybody else, no id or run twice."""
        w = world(SLUGS[0])
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            alone = ext.build(w, a, modules=[m for m in ext.MODULES if m != "review_lessons"])
            both = ext.build(w, b, modules=[m for m in ext.MODULES if m != "review_lessons"] + ["review_lessons"])
            x, y = digest(a), digest(b)
            jobs = [(j["skill"], j["run"]) for j in json.loads((Path(b) / "ext_jobs.json").read_text(encoding="utf-8"))]
        self.assertEqual({k: v for k, v in x.items() if k != "ext_jobs.json"}, {k: y[k] for k in x if k != "ext_jobs.json"})
        self.assertEqual(both[:len(alone)], alone)
        self.assertEqual(len(jobs), len(set(jobs)))

    def test_checks_and_jobs_are_valid(self):
        for slug in SLUGS:
            self.assertEqual(ext_jobs.validate(self.jobs[slug]), [])
            runs = {(j["skill"], j["run"]) for j in self.jobs[slug]}
            self.assertEqual(runs, {(c["skill"], c["run"]) for c in self.checks[slug]}, "a run without a check, or a check without a run")
            for j in self.jobs[slug]:
                for arg in (a for s in j["steps"] for a in s["argv"] if a.startswith("{data}/")):
                    self.assertTrue((self.root / slug / arg[7:]).is_file(), arg)
        for c in self.checks[SLUGS[0]] + self.checks[SLUGS[-1]]:
            self.assertEqual([e for e in validate.validate({"tags": {}, **c}, {"$defs": SCHEMA["$defs"], "$ref": "#/$defs/check"}) if not e.startswith("/tags")], [], c["id"])

    def test_every_class_can_be_failed_both_ways(self):
        """For each class: something that must be there, and something that must not, or a figure with one right value."""
        seen = defaultdict(set)
        for c in (c for cs in self.checks.values() for c in cs):
            seen[c["finding_type"]].add("value" if "value" in c["expect"] else c["expect"]["hit"])
        self.assertEqual({k for k in seen if not k.endswith("_stretch")}, set(rl.WIKI))
        for kind, how in seen.items():
            if not kind.endswith("_stretch"):
                self.assertTrue("value" in how or how == {True, False}, (kind, how))
        # and every company gets every class but those whose runs take turns
        for slug in SLUGS:
            self.assertGreaterEqual(len({c["finding_type"] for c in self.checks[slug]} & set(rl.WIKI)), len(rl.WIKI) - 2, slug)

    def test_empty_output_passes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            for c in self.checks[SLUGS[0]]:
                (Path(d) / SLUGS[0] / c["skill"] / c["run"]).mkdir(parents=True, exist_ok=True)
                got = adapter.evaluate_check(c, d, SLUGS[0])
                self.assertFalse(got["hit"] == c["expect"].get("hit") and got.get("ran", True), c["id"])

    def test_every_word_is_used(self):
        files = [(p, t) for d in self.text.values() for p, t in d.items()]
        cells = {x for p, t in files if p.suffix == ".csv" for line in csv.reader(t.splitlines()) for x in line}
        papers = {line for p, t in files if p.suffix == ".txt" for line in t.splitlines()}
        pools = (rl.NO_WORDS, rl.OK_WORDS, rl.WAIT_WORDS, rl.NO_ABROAD, rl.OK_ABROAD, rl.FAILED, rl.HELD, rl.HELD_ELSEWHERE, rl.NOT_HELD, rl.LOST, rl.WON, rl.CALLED_OFF, rl.NEVER_MADE, rl.MEETS, rl.MEETS_MORE, rl.UNREADABLE, rl.NO_REDLINE,
                 rl.FEE_WORDS, rl.ONE_OFF, rl.KNOWN_ONE_OFF, rl.SELLERS, rl.OTHERS, rl.NEW_DEAL, rl.OLD_DEAL, rl.LIKE_NEW)
        self.assertEqual([w for p in pools for w in p if w not in cells], [])
        for _, _, sentences in rl.SENTENCES.values():
            for s in sentences:
                shape = re.compile(".+".join(re.escape(x) for x in re.split(r"\{\w\}", s)))
                self.assertTrue(any(shape.fullmatch(x) for x in papers), s)

    def test_values_differ_between_companies(self):
        figures = {c["expect"]["value"] for cs in self.checks.values() for c in cs if c["finding_type"] == "les_charge_words" and "value" in c["expect"]}
        self.assertGreater(len(figures), 30)
        self.assertEqual({self.order(s) for s in SLUGS}, {"mdy", "dmy"})

    def test_every_check_names_its_source(self):
        self.assertEqual(set(rl.WIKI), set(rl.BASIS))
        for page in rl.WIKI.values():
            self.assertTrue((WIKI_DIR / page).is_file(), page)
        for c in (c for cs in self.checks.values() for c in cs):
            self.assertRegex(c["note"], r"; basis=.+; wiki=(metrics|failure-modes)/[\w-]+\.md$")

    # ---- what may not be in there

    def test_nothing_private(self):
        texts = [Path(rl.__file__).read_text(encoding="utf-8"), Path(__file__).read_text(encoding="utf-8").split("def test_nothing_private")[0]]
        texts += [t for d in self.text.values() for t in d.values()] + [json.dumps(c, ensure_ascii=False) for c in self.checks.values()]
        for t in texts:
            low = t.lower()
            self.assertEqual([x for x in ("gmail", "/users/", "/home/", "/private/", "hotmail", "outlook.com") if x in low], [])
            self.assertEqual([h for h in re.findall(r"@([\w-]+(?:\.[\w-]+)+)", t) if not h.endswith(".example")], [])

    def test_no_skill_is_imported(self):
        src = Path(rl.__file__).read_text(encoding="utf-8")
        self.assertLessEqual(set(re.findall(r"^\s*(?:from|import) (\w+)", src, re.M)), {"csv", "datetime", "io", "json", "common", "ext"})


if __name__ == "__main__":
    unittest.main()
