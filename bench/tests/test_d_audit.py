"""Lane D tests: bench/audit_world.py against the tiny fixture and mutated copies. Run:
python3 -m unittest discover -s bench/tests -p 'test_d_*.py'
"""
import argparse
import codecs
import contextlib
import copy
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BENCH)
import audit_world as AW  # noqa: E402

with open(os.path.join(BENCH, "fixtures", "tiny", "world.json"), encoding="utf-8") as f:
    TINY = json.load(f)
with open(os.path.join(BENCH, "fixtures", "tiny", "key.json"), encoding="utf-8") as f:
    TINY_KEY = json.load(f)
ARCH = AW.read_json(os.path.join(BENCH, "archetypes.json"))
ROSTER = AW.read_json(os.path.join(BENCH, "roster.json"))


def opts(**kw):
    base = dict(skip_exports=True, skip_keys=True, skip_determinism=True, compare_committed=True,
                gen_cmd=AW.DEFAULT_GEN_CMD, timeout=60, tmp=tempfile.gettempdir())
    base.update(kw)
    return argparse.Namespace(**base)


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def quiet(fn, *a):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a)


def find(rec, section=None, check=None, severity="fail"):
    return [f for f in rec.findings if (section is None or f["section"] == section)
            and (check is None or f["check"] == check) and f["severity"] == severity]


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-d-audit-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def audit(self, world, key=None, data=None, roster=None, **kw):
        wp = os.path.join(self.tmp, "world.json")
        with open(wp, "w", encoding="utf-8") as f:
            f.write(json.dumps(world, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
        kp = None
        if key is not None:
            kp = os.path.join(self.tmp, "key.json")
            with open(kp, "w", encoding="utf-8") as f:
                json.dump(key, f)
        o = opts(**kw)
        if key is not None:
            o.skip_keys = False
        if data is not None:
            o.skip_exports = False
        return AW.audit_company(world["company"]["slug"], wp, kp, data, o, roster or {"companies": []}, ARCH)


class TinyIsClean(Tmp):
    def test_tiny_world_has_no_hard_failure(self):
        a = self.audit(copy.deepcopy(TINY), key=copy.deepcopy(TINY_KEY))
        self.assertEqual([], find(a), "tiny fixture must audit clean")
        for s in ("schema", "refs", "dates", "snapshots", "billing", "arr", "pricing", "documents", "events",
                  "privacy", "keys"):
            self.assertEqual("PASS" if s != "keys" else "WARN", a.section_status(s), s)

    def test_planted_duplicate_invoice_is_reported_as_planted_not_failed(self):
        a = self.audit(copy.deepcopy(TINY))
        planted = find(a, "billing", "invoices_vs_contract", severity="planted")
        self.assertEqual(1, len(planted))
        self.assertIn("tinmarsh-DD-dupinvoice-01", planted[0]["plants"])
        self.assertIn("INV-0005", planted[0]["records"])


class Consistency(Tmp):
    def test_unregistered_duplicate_invoice_fails(self):
        w = copy.deepcopy(TINY)
        w["plants"] = [p for p in w["plants"] if p["skill"] != "deal-desk"]
        a = self.audit(w)
        f = find(a, "billing", "invoices_vs_contract")
        self.assertEqual(1, len(f))
        self.assertIn("2026-07..2027-06", f[0]["message"])

    def test_snapshot_not_equal_to_replay_fails(self):
        w = copy.deepcopy(TINY)
        row = next(s for s in w["snapshots"] if s["opportunity_id"] == "O003" and s["snapshot_date"] == "2026-11-09")
        row["amount"] = 30000.0  # pre-change value; replay says 36000 after 2026-10-01
        a = self.audit(w)
        self.assertTrue(any("amount 30000.0, replay gives 36000.0" in f["message"]
                            for f in find(a, "snapshots", "replay_mismatch")))

    def test_missing_and_extra_snapshot_rows_fail(self):
        w = copy.deepcopy(TINY)
        w["snapshots"] = [s for s in w["snapshots"] if not (s["opportunity_id"] == "O007"
                                                            and s["snapshot_date"] == "2026-11-16")]
        extra = dict(w["snapshots"][0], opportunity_id="O007", snapshot_date="2026-11-09")
        w["snapshots"].append(extra)  # O007 is created 2026-11-10
        a = self.audit(w)
        self.assertEqual(1, len(find(a, "snapshots", "missing_row")))
        self.assertEqual(1, len(find(a, "snapshots", "extra_row")))

    def test_arr_bridge_that_does_not_foot_fails(self):
        w = copy.deepcopy(TINY)
        row = next(r for r in w["arr_movements"] if r["account_id"] == "A001" and r["month"] == "2026-11")
        row["starting"] = 50000.0
        a = self.audit(w)
        self.assertEqual(1, len(find(a, "arr", "foot_month_to_month")))

    def test_contract_value_change_breaks_billing_arr_and_document_truth(self):
        w = copy.deepcopy(TINY)
        next(c for c in w["contracts"] if c["id"] == "K001")["annual_value"] = 50000.0
        a = self.audit(w)
        self.assertTrue(find(a, "billing", "invoices_vs_contract"))
        self.assertTrue(find(a, "arr", "arr_vs_contracts"))
        self.assertTrue(any("arr=48000.0" in f["message"] for f in find(a, "documents", "truth_vs_contract")))

    def test_stage_history_out_of_order_fails(self):
        w = copy.deepcopy(TINY)
        evs = [e for e in w["stage_events"] if e["opportunity_id"] == "O003"]
        evs[1]["entered_date"], evs[2]["entered_date"] = evs[2]["entered_date"], evs[1]["entered_date"]
        a = self.audit(w)
        self.assertEqual(1, len(find(a, "dates", "stage_history_order")))

    def test_broken_close_date_chain_fails(self):
        w = copy.deepcopy(TINY)
        ch = [c for c in w["close_date_changes"] if c["opportunity_id"] == "O003"]
        ch[2]["from_close_date"] = "2026-09-15"
        a = self.audit(w)
        self.assertEqual(1, len(find(a, "dates", "close_date_chain")))

    def test_dangling_foreign_key_fails(self):
        w = copy.deepcopy(TINY)
        next(o for o in w["opportunities"] if o["id"] == "O001")["account_id"] = "A999"
        a = self.audit(w)
        self.assertTrue(any("'A999' not found" in f["message"] for f in find(a, "refs", "foreign_key")))

    def test_line_item_off_price_book_fails(self):
        w = copy.deepcopy(TINY)
        li = next(o for o in w["opportunities"] if o["id"] == "O001")["deal_terms"]["line_items"][1]
        li["list_price"] = 360.0  # SEAT was 300 until the 2026-01-01 price change
        li["net_price"] = 288.0
        a = self.audit(w)
        self.assertEqual(1, len(find(a, "pricing", "list_price")))
        self.assertEqual(1, len(find(a, "pricing", "amount_vs_line_items")))

    def test_net_price_not_list_times_discount_fails(self):
        w = copy.deepcopy(TINY)
        next(o for o in w["opportunities"] if o["id"] == "O001")["deal_terms"]["line_items"][0]["net_price"] = 19000.0
        a = self.audit(w)
        self.assertEqual(1, len(find(a, "pricing", "net_price")))

    def test_quote_total_plant_must_equal_price_book_arithmetic(self):
        w = copy.deepcopy(TINY)
        # Q001: PLAT-CORE 24000 x 0.8 + 40 SEAT x 360 (2027 price) = 33600 ACV, 12 months.
        plant = copy.deepcopy(next(p for p in w["plants"] if p["skill"] == "cpq"))
        plant.update(id="tinmarsh-CPQ-acv-01", finding_type="exact_acv", **{"class": "numeric"})
        plant["expected"]["value"] = 33600.0
        w["plants"].append(plant)
        self.assertEqual([], find(self.audit(w), "pricing", "quote_total"))
        plant["expected"]["value"] = 36000.0
        self.assertEqual(1, len(find(self.audit(w), "pricing", "quote_total")))

    def test_document_truth_must_match_its_blocks_and_contract(self):
        w = copy.deepcopy(TINY)
        w["documents"][0]["expected"]["fields"]["term_length"]["value"] = 12
        a = self.audit(w)
        self.assertEqual(1, len(find(a, "documents", "truth_vs_blocks")))
        self.assertEqual(1, len(find(a, "documents", "truth_vs_contract")))

    def test_instruction_like_count_must_match_blocks(self):
        w = copy.deepcopy(TINY)
        w["documents"][0]["expected"]["instruction_like_lines"] = 0
        self.assertEqual(1, len(find(self.audit(w), "documents", "instruction_like_count")))


class Events(Tmp):
    def test_pricing_change_without_price_step_fails(self):
        w = copy.deepcopy(TINY)
        w["price_changes"] = []
        a = self.audit(w)
        self.assertTrue(any("EV01" in f["message"] for f in find(a, "events", "event_not_detected")))

    def test_layoff_without_departure_fails(self):
        w = copy.deepcopy(TINY)
        next(e for e in w["employees"] if e["id"] == "E04")["departure_date"] = None
        a = self.audit(w)
        self.assertTrue(any("EV02" in f["message"] for f in find(a, "events", "event_not_detected")))

    def test_roster_event_missing_from_world_fails(self):
        roster = {"companies": [{"slug": "tinmarsh", "events": [
            {"id": "EV01", "date": "2026-01-01", "kind": "pricing_change", "expected_traces": [{}]},
            {"id": "EV09", "date": "2025-01-01", "kind": "reorg", "expected_traces": []}]}]}
        a = self.audit(copy.deepcopy(TINY), roster=roster)
        f = find(a, "events", "roster_event_missing")
        self.assertEqual(1, len(f))
        self.assertIn("EV09", f[0]["message"])

    def test_trace_records_must_exist(self):
        w = copy.deepcopy(TINY)
        w["events"][1]["expected_traces"][0]["record_ids"].append("O404")
        self.assertEqual(1, len(find(self.audit(w), "events", "trace_records_missing")))


class Privacy(Tmp):
    def scan(self, mutate):
        w = copy.deepcopy(TINY)
        mutate(w)
        return find(self.audit(w), "privacy")

    def test_real_email_domain_fails(self):
        def m(w):
            w["contacts"][0]["email"] = "hana.ostrow@brackwellfoods.com"
        self.assertTrue(any(f["check"] == "real_domain" for f in self.scan(m)))

    def test_free_mail_contact_with_generated_local_part_passes(self):
        def m(w):
            w["contacts"][0]["email"] = "hana.ostrow@gmail.com"
        self.assertEqual([], self.scan(m))

    def test_free_mail_address_not_tied_to_a_contact_fails(self):
        def m(w):
            w["calls"][0]["lines"][0]["text"] += " Write to someone.else@outlook.com."
        self.assertTrue(any(f["check"] == "free_mail_not_fictional" for f in self.scan(m)))

    def test_brand_name_fails(self):
        def m(w):
            w["accounts"][0]["name"] = "Salesforce Foods Ltd"
        self.assertTrue(any(f["check"] == "brand_name" for f in self.scan(m)))

    def test_forbidden_project_name_fails(self):
        name = codecs.decode("Sveroenva", "rot13")

        def m(w):
            w["company"]["backstory"] += f" Built with {name}."
        self.assertTrue(any(f["check"] == "forbidden_name" for f in self.scan(m)))

    def test_secret_like_string_fails(self):
        def m(w):
            w["calls"][0]["lines"][0]["text"] += " key AKIA" + "ABCDEFGHIJKLMNOP"
        self.assertTrue(any(f["check"] == "secret_like" for f in self.scan(m)))

    def test_bare_real_domain_in_text_fails(self):
        def m(w):
            w["company"]["backstory"] += " See brackwell.io for details."
        self.assertTrue(any(f["check"] == "real_domain" for f in self.scan(m)))


class Realism(unittest.TestCase):
    def world(self, won, lost, cycle):
        w = copy.deepcopy(TINY)
        opps = []
        for i in range(won + lost):
            o = copy.deepcopy(w["opportunities"][0])
            o.update(id=f"X{i}", status="won" if i < won else "lost", created_date="2025-01-01",
                     close_date=(AW.D("2025-01-01") + AW.datetime.timedelta(days=cycle)).isoformat())
            opps.append(o)
        w["opportunities"] = opps
        return w

    def test_win_rate_and_cycle(self):
        m = AW.realism_metrics(self.world(10, 30, 60))
        self.assertEqual((25.0, 40), m["win_rate_pct"])
        self.assertEqual((60, 10), m["median_cycle_days"])

    def test_outside_band_fails_inside_passes(self):
        a = AW.Audit("tinmarsh", None)
        AW.check_realism(a, self.world(5, 45, 60), ARCH)  # 10% vs midmarket_saas [18, 30]
        self.assertEqual(1, len(find(a, "realism", "win_rate_pct")))
        a = AW.Audit("tinmarsh", None)
        AW.check_realism(a, self.world(10, 30, 60), ARCH)  # 25%
        self.assertEqual([], find(a, "realism", "win_rate_pct"))
        self.assertEqual([], find(a, "realism", "win_rate_pct", severity="warn"))

    def test_small_sample_outside_band_but_overlapping_interval_warns(self):
        a = AW.Audit("tinmarsh", None)
        AW.check_realism(a, self.world(14, 26, 60), ARCH)  # 35% on n=40, 80% interval overlaps [18, 30]
        self.assertEqual([], find(a, "realism", "win_rate_pct"))
        self.assertEqual(1, len(find(a, "realism", "win_rate_pct", severity="warn")))

    def test_win_rate_counts_new_business_only(self):
        w = self.world(10, 30, 60)
        for o in w["opportunities"][:5]:
            o["type"] = "renewal"
        v, n = AW.realism_metrics(w)["win_rate_pct"]
        self.assertEqual(35, n)
        self.assertAlmostEqual(100 * 5 / 35, v)


class ExportsAndKeys(Tmp):
    def make_data(self, extra_rows=(), drop=()):
        d = tempfile.mkdtemp(prefix="data-", dir=self.tmp)
        os.makedirs(os.path.join(d, "pipeline-forecast"))
        os.makedirs(os.path.join(d, "call-notes", "calls"))
        os.makedirs(os.path.join(d, "call-notes", "emails"))
        os.makedirs(os.path.join(d, "doc-extract"))
        rows = ["Id,AccountId,Amount"] + [f"{o['id']},{o['account_id']},{o['amount']}" for o in TINY["opportunities"]
                                         if o["id"] not in drop]
        rows += ["K001,A001,1", "K002,A002,1", "Q001,A001,1", "pipeline_q4,,96000"] + list(extra_rows)
        with open(os.path.join(d, "pipeline-forecast", "opportunities.csv"), "w", encoding="utf-8") as f:
            f.write("\n".join(rows) + "\n")
        for name in ("calls/c001-quillon.txt", "emails/th001-quillon-1.eml", "emails/th001-quillon-2.eml"):
            with open(os.path.join(d, "call-notes", name), "w", encoding="utf-8") as f:
                f.write("From: rowan.pell@tinmarsh.example\n\nNotes.\n")
        with open(os.path.join(d, "doc-extract", "DOC001.docx"), "wb") as f:
            f.write(b"not a zip but named for the document")
        return d

    def test_clean_export_and_key_pass(self):
        a = self.audit(copy.deepcopy(TINY), key=copy.deepcopy(TINY_KEY), data=self.make_data())
        self.assertEqual([], find(a, "exports"))
        self.assertEqual([], find(a, "keys"))
        self.assertEqual("PASS", a.section_status("exports"))

    def test_untraced_export_row_fails(self):
        a = self.audit(copy.deepcopy(TINY), data=self.make_data(extra_rows=["ZZZ-1,nowhere,5"]))
        f = find(a, "exports", "row_untraced")
        self.assertEqual(1, len(f))
        self.assertIn("opportunities.csv line", f[0]["message"])

    def test_manifest_trace_column_is_checked_row_by_row(self):
        d = self.make_data(extra_rows=["A001,O001,5"])  # an account id in the opportunity column
        man = {"skills": {"pipeline-forecast": {"dir": "pipeline-forecast", "files": {
            "opportunities.csv": {"trace": {"collection": "opportunities", "column": "Id"}}}}}}
        with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(man, f)
        self.assertEqual([], find(self.audit(copy.deepcopy(TINY), data=d), "exports"),
                         "A001 is a world entity, so the declared column still traces")
        d2 = self.make_data(extra_rows=["X-1,O001,5"])
        shutil.copy(os.path.join(d, "manifest.json"), os.path.join(d2, "manifest.json"))
        f = find(self.audit(copy.deepcopy(TINY), data=d2), "exports", "row_untraced")
        self.assertEqual(1, len(f))
        self.assertIn("column 'Id'", f[0]["message"])

    def test_key_record_missing_from_exports_fails(self):
        a = self.audit(copy.deepcopy(TINY), key=copy.deepcopy(TINY_KEY), data=self.make_data(drop=("O004",)))
        f = find(a, "keys", "record_not_in_exports")
        self.assertTrue(f)
        self.assertTrue(all("'O004'" in x["message"] for x in f))

    def test_key_fingerprint_must_match_world(self):
        key = copy.deepcopy(TINY_KEY)
        key["world_fingerprint"] = "0" * 64
        self.assertEqual(1, len(find(self.audit(copy.deepcopy(TINY), key=key), "keys", "fingerprint")))

    def test_key_plant_must_exist(self):
        key = copy.deepcopy(TINY_KEY)
        key["checks"][0]["plant_id"] = "tinmarsh-PF-nope-01"
        self.assertEqual(1, len(find(self.audit(copy.deepcopy(TINY), key=key), "keys", "plant_missing")))

    def write_truth(self, d, mutate=None):
        doc = TINY["documents"][0]
        gt = dict(document_id=doc["id"], file="inputs/" + doc["file_name"], **copy.deepcopy(doc["expected"]))
        if mutate:
            mutate(gt)
        os.makedirs(os.path.join(d, "doc-extract", "ground_truth"), exist_ok=True)
        with open(os.path.join(d, "doc-extract", "ground_truth", "DOC001.json"), "w", encoding="utf-8") as f:
            json.dump(gt, f)

    def test_exported_ground_truth_must_equal_world_truth(self):
        d = self.make_data()
        self.assertEqual(1, len(find(self.audit(copy.deepcopy(TINY), data=d), "documents", "ground_truth_missing")))
        self.write_truth(d)
        self.assertEqual([], find(self.audit(copy.deepcopy(TINY), data=d), "documents"))

        def bump(gt):
            gt["fields"]["term_length"]["value"] = 12
        self.write_truth(d, bump)
        f = find(self.audit(copy.deepcopy(TINY), data=d), "documents", "exported_ground_truth")
        self.assertEqual(1, len(f))
        self.assertIn("term_length", f[0]["message"])

    def test_missing_export_folder_fails(self):
        a = self.audit(copy.deepcopy(TINY), data=os.path.join(self.tmp, "nope"))
        self.assertEqual(1, len(find(a, "exports", "missing")))


class Determinism(Tmp):
    def gen(self, body):
        p = os.path.join(self.tmp, "fakegen.py")
        with open(p, "w", encoding="utf-8") as f:
            f.write("import os, sys, shutil\nslug, out = sys.argv[1], sys.argv[2]\n"
                    "os.makedirs(os.path.join(out, slug))\n" + body)
        return f"{sys.executable} {p} {{slug}} {{out}}"

    def run_det(self, body, compare=True):
        cmd = self.gen(body)
        return self.audit(copy.deepcopy(TINY), skip_determinism=False, gen_cmd=cmd, compare_committed=compare,
                          tmp=self.tmp)

    def test_identical_runs_pass(self):
        src = os.path.join(self.tmp, "world.json")
        a = self.run_det(f"shutil.copy({src!r}, os.path.join(out, slug, 'world.json'))\n")
        self.assertEqual([], find(a, "determinism"))
        self.assertEqual("PASS", a.section_status("determinism"))

    def test_differing_runs_fail(self):
        a = self.run_det("open(os.path.join(out, slug, 'world.json'), 'wb').write(os.urandom(16))\n", compare=False)
        self.assertEqual(1, len(find(a, "determinism", "runs_differ")))

    def test_stale_committed_world_fails(self):
        a = self.run_det("open(os.path.join(out, slug, 'world.json'), 'w').write('{}')\n")
        self.assertEqual(1, len(find(a, "determinism", "committed_stale")))

    def test_generator_error_fails(self):
        a = self.run_det("sys.exit(3)\n")
        self.assertEqual(1, len(find(a, "determinism", "generator_failed")))


class Cli(Tmp):
    def test_cli_writes_reports_and_exit_codes(self):
        out = os.path.join(self.tmp, "out")
        args = ["--world", os.path.join(BENCH, "fixtures", "tiny", "world.json"), "--key",
                os.path.join(BENCH, "fixtures", "tiny", "key.json"), "--skip-exports", "--skip-determinism",
                "--out", out]
        self.assertEqual(0, quiet(AW.main, args))
        first = text(os.path.join(out, "audit.json"))
        self.assertTrue(os.path.exists(os.path.join(out, "AUDIT.md")))
        self.assertEqual(0, quiet(AW.main, args))
        self.assertEqual(first, text(os.path.join(out, "audit.json")), "deterministic")
        w = copy.deepcopy(TINY)
        w["snapshots"][0]["amount"] = 1.0
        bad = os.path.join(self.tmp, "bad.json")
        with open(bad, "w", encoding="utf-8") as f:
            json.dump(w, f)
        args[1] = bad
        args[3] = os.devnull
        self.assertEqual(1, quiet(AW.main, args[:2] + ["--skip-keys", "--skip-exports", "--skip-determinism", "--out",
                                                       out]))
        self.assertIn("FAIL", text(os.path.join(out, "AUDIT.md")))

    def test_roster_company_without_world_fails(self):
        out = os.path.join(self.tmp, "out")
        rc = quiet(AW.main, ["--slug", "lumenquay", "--worlds", os.path.join(self.tmp, "none"), "--out", out,
                             "--skip-determinism"])
        self.assertEqual(1, rc)
        self.assertEqual(["lumenquay"], AW.read_json(os.path.join(out, "audit.json"))["roster_missing"])


if __name__ == "__main__":
    unittest.main()
