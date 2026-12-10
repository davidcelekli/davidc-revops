"""Lane B2: cpq and claim-check exporters (bench/gen/export_cpq.py, export_claims.py)."""
import copy
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
REPO = BENCH.parent
sys.path.insert(0, str(BENCH / "gen"))
import export_claims as ecl  # noqa: E402
import export_cpq as ecp  # noqa: E402

TINY = json.loads((BENCH / "fixtures" / "tiny" / "world.json").read_text())


def fill(argv, data, run):
    return [a.replace("{data}", data).replace("{run}", run) for a in argv]


class CpqUnits(unittest.TestCase):
    def test_catalogue_csv(self):
        rows = {r[0]: r for r in ecp.products_rows(TINY)}
        self.assertEqual(rows["SEAT"], ["SEAT", "User seat", "seats", "One named user for a year", "360", "user",
                                        "recurring", "true", "CAD"])
        self.assertEqual(rows["LEGACY-RPT"][7], "false")
        rules = {r[0]: r for r in ecp.rules_rows(TINY)}
        self.assertEqual(rules["Services discount limit"][3], "services")
        self.assertEqual(json.loads(rules["Seat minimum"][8]), {"min_quantity": "10"})

    def test_quote_request_drops_nulls_and_binds_quote_approvals(self):
        w = copy.deepcopy(TINY)
        q = w["quotes"][0]
        req = ecp.quote_request(w, q)
        self.assertEqual(req["lines"], [{"sku": "PLAT-CORE", "quantity": "1", "discount_percent": "20"},
                                        {"sku": "SEAT", "quantity": "40"}])
        self.assertNotIn("approved", req)
        w["approvals"].append({"id": "AP9", "subject": "quote", "subject_id": "Q001", "discount_pct": 20.0,
                               "required_role": "Manager", "approver_role": "Manager", "approver_id": "E02",
                               "requested_at": "2026-12-01", "approved_at": "2026-12-02"})
        q["term_months"] = 24
        self.assertEqual(ecp.quote_request(w, q)["approved"], [
            {"year": "Year 1", "sku": "PLAT-CORE", "discount_percent": "20", "by": "Manager", "at": "2026-12-02"},
            {"year": "Year 2", "sku": "PLAT-CORE", "discount_percent": "20", "by": "Manager", "at": "2026-12-02"}])

    def test_signers_in_template_step_order_with_fixed_times(self):
        s = ecp.signers(TINY["quotes"][0])
        self.assertEqual([(x["role"], x["now"]) for x in s],
                         [("client", "2026-12-18T10:00:00Z"), ("provider", "2026-12-19T15:30:00Z")])


class CpqExport(unittest.TestCase):
    def test_signed_and_tampered_folders_verify_as_expected(self):
        w = copy.deepcopy(TINY)
        for qid, tamper in (("Q002", "edit_document_md"), ("Q003", "extra_file")):
            w["quotes"].append(dict(copy.deepcopy(w["quotes"][0]), id=qid, tamper=tamper))
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            paths = ecp.export(w, a)
            ecp.export(w, b)
            for p in paths:
                self.assertEqual(p.read_bytes(), (Path(b) / p.relative_to(a)).read_bytes(), str(p))
            text = "".join(p.read_bytes().decode("latin-1") for p in paths)
            self.assertNotIn(a, text)
            manifest = {m["id"]: m for m in json.loads(Path(a, "cpq/manifest.json").read_text())["quotes"]}
            self.assertFalse(Path(a, "cpq/quotes/Q001.tamper.json").exists())
            self.assertEqual(json.loads(Path(a, "cpq/quotes/Q003.tamper.json").read_text())["file"], "notes.txt")
            self.assertEqual(json.loads(Path(a, "cpq/quotes/Q002.signers.json").read_text())[0]["role"], "client")
            self.assertEqual(manifest["Q001"]["verify_target"], "signed/Q001")
            self.assertEqual(manifest["Q002"]["verify_target"], "signed/Q002.tampered")
            self.assertEqual(sorted(p.name for p in Path(a, "cpq/signed/Q003.tampered").iterdir())[-2:],
                             ["notes.txt", "signed.pdf"])
            for qid, want in (("Q001", 0), ("Q002", 1)):
                p = subprocess.run(["node", "skills/revops-cpq/scripts/verify.ts", "--signed",
                                    f"{a}/cpq/{manifest[qid]['verify_target']}"], cwd=REPO, capture_output=True, text=True)
                self.assertEqual(p.returncode, want, qid)
                self.assertEqual(json.loads(p.stdout)["ok"], want == 0, qid)

    def test_quote_approval_releases_a_deep_discount(self):
        w = copy.deepcopy(TINY)
        w["quotes"][0]["lines"][0]["discount_percent"] = "35"
        w["quotes"][0]["term_months"] = 24
        w["approvals"].append({"id": "AP9", "subject": "quote", "subject_id": "Q001", "discount_pct": 35.0,
                               "required_role": "CFO", "approver_role": "CFO", "approver_id": "E01",
                               "requested_at": "2026-12-01", "approved_at": "2026-12-02"})
        with tempfile.TemporaryDirectory() as tmp:
            ecp.export(w, tmp)
            argv = [a.replace("{id}", "Q001") for a in fill(json.loads(Path(tmp, "cpq/commands.json").read_text())["price"], tmp, f"{tmp}/out")]
            p = subprocess.run(argv, cwd=REPO, capture_output=True, text=True)
            self.assertEqual(json.loads(p.stdout)["status"], "ready", p.stdout[-400:])

    def test_tamper_on_a_quote_that_is_not_ready_raises(self):
        w = copy.deepcopy(TINY)
        w["quotes"][0]["tamper"] = "extra_file"
        w["quotes"][0]["lines"][0]["discount_percent"] = "35"
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "needs_approval"):
            ecp.export(w, tmp)


class Claims(unittest.TestCase):
    def test_draft_claims_and_data(self):
        md = ecl.draft_markdown(TINY["qbr"])
        self.assertTrue(md.startswith("# QBR draft: 2026-Q4\n\n## Summary\n\n<!-- Note"))
        claims = ecl.claims_file(TINY["qbr"])["claims"]
        self.assertFalse(any("truth" in c for c in claims))
        self.assertEqual(claims[0]["source"]["file"], "deals.csv")
        header, rows = ecl.collection_csv(TINY, "targets.csv")
        self.assertEqual([r[header.index("period")] for r in rows], ["2026-Q3", "2026-Q4"])
        header, rows = ecl.collection_csv(TINY, "deals.csv")
        self.assertNotIn("deal_terms", header)
        self.assertIn("deal_id", header)
        self.assertEqual(rows[0][header.index("new_logo")], "yes")

    def test_home_currency_amounts_and_claim_granularity(self):
        w = copy.deepcopy(TINY)
        w["company"]["fx_to_home"] = {"CAD": 1.0, "USD": 1.25}
        w["opportunities"][0]["currency"] = "USD"
        w["targets"] += [{"currency": "CAD", "metric": "bookings", "owner_id": None, "period": "2026", "target": 300000.0}]
        header, rows = ecl.collection_csv(w, "deals.csv")
        o1 = dict(zip(header, rows[0]))
        self.assertEqual((o1["amount"], o1["amount_original"], o1["currency"]), ("60000", "48000", "USD"))
        header, rows = ecl.collection_csv(w, "targets.csv")
        self.assertEqual([r[header.index("period")] for r in rows], ["2026-Q3", "2026-Q4"])
        w["qbr"]["claims"][1]["source"]["filter"]["owner_id"] = ""
        header, rows = ecl.collection_csv(w, "targets.csv")
        self.assertEqual(sorted(r[header.index("owner_id")] or "" for r in rows), ["", "", "E03"])
        with self.assertRaisesRegex(ValueError, "no world collection"):
            ecl.collection_csv(TINY, "bookings.csv")

    def test_table_lines_stay_together(self):
        qbr = dict(TINY["qbr"], sections=[{"heading": "Pipeline", "lines": ["Intro.", "| Segment | ARR |", "|---|---|", "| SMB | $1k |"]}])
        self.assertIn("Intro.\n\n| Segment | ARR |\n|---|---|\n| SMB | $1k |\n", ecl.draft_markdown(qbr))

    def test_check_claims_recomputes_the_world_truth(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = ecl.export(TINY, tmp)
            self.assertEqual(sorted(str(p.relative_to(tmp)) for p in paths if "/data/" in str(p)),
                             ["claim-check/data/deals.csv", "claim-check/data/targets.csv"])
            cmds = json.loads(Path(tmp, "claim-check/commands.json").read_text())
            self.assertIn("--commentary", cmds["pack"])
            self.assertEqual(json.loads(Path(tmp, "claim-check/pack.json").read_text()), {"kind": "qbr"})
            self.assertFalse(Path(tmp, "claim-check/revenue").exists())
            p = subprocess.run(fill(cmds["check"], tmp, f"{tmp}/out"), cwd=REPO, capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 0, p.stderr[-500:])
            rows = {r["id"]: r for r in csv.DictReader(io.StringIO(Path(tmp, "out/claim-check/check/claim_results.csv").read_text()))}
            for c in TINY["qbr"]["claims"]:
                self.assertAlmostEqual(float(rows[c["id"]]["recomputed"]), c["truth"]["recomputed"], msg=c["id"])
            self.assertEqual(rows["pipeline_q4"]["verdict"], "FALSE")


if __name__ == "__main__":
    unittest.main()
