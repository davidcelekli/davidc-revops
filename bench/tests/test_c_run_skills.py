"""Lane C: run_skills.py planning (input convention, phases, order) and execution records."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import c_helpers as h
import run_skills as rs

TINY = os.path.join(h.BENCH, "fixtures", "tiny")


def argv_of(job):
    return [rs.rel(a) if os.path.isabs(a) else a for a in job.steps[0]]


class PlanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = os.path.join(self.tmp.name, "data", "acme")
        for rp in ["pipeline-forecast/opportunities.csv", "pipeline-forecast/targets.csv", "renewals/contracts.csv",
                   "cpq/products.csv", "cpq/price_rules.csv", "cpq/quotes/Q9.json", "cpq/quotes/Q9.changes.json",
                   "cpq/quotes/Q1.json", "doc-extract/documents/D2.pdf", "doc-extract/documents/D1.docx",
                   "doc-extract/documents/D1.options.json", "doc-extract/documents/ground_truth.json",
                   "call-notes/records.csv", "call-notes/calls/a.txt", "call-notes/emails/b.eml",
                   "call-notes/proposals.json", "claim-check/qbr_draft.md", "claim-check/claims.json",
                   "claim-check/commentary.json"]:
            h.write(os.path.join(d, rp), "{}" if rp.endswith(".json") else "x\n")
        h.write(os.path.join(d, "doc-extract/documents/D1.options.json"), '{"date_order": "dmy"}')
        h.write(os.path.join(d, "meta.json"), '{"as_of": "2026-11-30", "fy_start_month": 2}')
        self.data = os.path.join(self.tmp.name, "data")
        self.out = os.path.join(self.tmp.name, "out", "r1")
        self.jobs = rs.plan(self.data, self.out, ["acme"], set())

    def tearDown(self):
        self.tmp.cleanup()

    def by(self, skill, run):
        return next(j for j in self.jobs if j.skill == skill and j.run == run)

    def test_runs_and_deterministic_order(self):
        got = [(j.skill, j.run) for j in self.jobs]
        self.assertEqual(got, [
            ("pipeline-forecast", "main"), ("renewals", "main"), ("cpq", "Q1"), ("cpq", "Q9"), ("cpq", "catalogue"),
            ("doc-extract", "D1"), ("doc-extract", "D2"), ("call-notes", "email"), ("call-notes", "notes"),
            ("claim-check", "check"), ("claim-check", "pack"),
            ("dashboards", "call-notes"), ("dashboards", "data-audit"), ("dashboards", "deal-desk"),
            ("dashboards", "icp-scoring"), ("dashboards", "pipeline-forecast"), ("dashboards", "territories")])

    def test_phases_put_dependants_after_sources(self):
        phases = {(j.skill, j.run): j.phase for j in self.jobs}
        self.assertEqual(phases[("renewals", "main")], 2)
        self.assertEqual(phases[("dashboards", "pipeline-forecast")], 2)
        self.assertEqual(phases[("claim-check", "pack")], 3)
        self.assertEqual(phases[("doc-extract", "D1")], 1)

    def test_only_existing_files_are_passed_with_as_of_and_fiscal_year(self):
        a = argv_of(self.by("pipeline-forecast", "main"))
        self.assertIn("--opportunities", a)
        self.assertIn("--targets", a)
        self.assertNotIn("--snapshots", a)
        self.assertEqual(a[a.index("--as-of") + 1], "2026-11-30")
        self.assertEqual(a[a.index("--fiscal-year-start") + 1], "2")
        self.assertTrue(a[-1].endswith("acme/pipeline-forecast/main"))

    def test_renewals_points_at_this_runs_doc_extract(self):
        a = argv_of(self.by("renewals", "main"))
        self.assertTrue(a[a.index("--doc-extract") + 1].endswith("r1/acme/doc-extract"))

    def test_cpq_doc_and_call_notes_conventions(self):
        self.assertIn("--changes", argv_of(self.by("cpq", "Q9")))
        self.assertNotIn("--changes", argv_of(self.by("cpq", "Q1")))
        d1 = argv_of(self.by("doc-extract", "D1"))
        self.assertEqual(d1[d1.index("--date-order") + 1], "dmy")
        self.assertFalse(any(j.run in ("ground_truth", "D1.options") for j in self.jobs))
        self.assertIn("--proposals", argv_of(self.by("call-notes", "notes")))
        self.assertNotIn("--proposals", argv_of(self.by("call-notes", "email")))

    def test_claim_pack_never_passes_root(self):
        self.assertNotIn("--root", argv_of(self.by("claim-check", "pack")))

    def test_claim_check_uses_lane_b2_commands_json(self):
        folder = os.path.join(self.data, "acme", "claim-check")
        h.write(os.path.join(folder, "commands.json"), json.dumps({
            "check": ["python3", "skills/revops-board-deck-check/scripts/check_claims.py", "--doc",
                      "{data}/claim-check/qbr_draft.md", "--out", "{run}/claim-check/check"],
            "pack": ["python3", "skills/revops-board-deck-check/scripts/build_pack.py", "--kind", "qbr", "--pipeline",
                     "{run}/pipeline-forecast/main", "--revenue", "{revenue}", "--out", "{run}/claim-check/pack"]}))
        jobs = {j.run: j for j in rs.plan(self.data, self.out, ["acme"], {"claim-check"})}
        check, pack = jobs["check"].steps[0], jobs["pack"].steps[0]
        self.assertEqual(check[0], sys.executable)
        self.assertEqual(check[1], os.path.join(h.REPO, "skills/revops-board-deck-check/scripts/check_claims.py"))
        self.assertEqual(check[3], os.path.join(self.data, "acme", "claim-check", "qbr_draft.md"))
        self.assertEqual(check[-1], os.path.join(self.out, "acme", "claim-check", "check"))
        self.assertNotIn("--revenue", pack, "no revenue/ folder: flag dropped")
        self.assertEqual(jobs["pack"].phase, 3)
        os.makedirs(os.path.join(folder, "revenue"))
        pack = {j.run: j for j in rs.plan(self.data, self.out, ["acme"], {"claim-check"})}["pack"].steps[0]
        self.assertEqual(pack[pack.index("--revenue") + 1], os.path.join(folder, "revenue"))

    def test_skill_filter(self):
        jobs = rs.plan(self.data, self.out, ["acme"], {"cpq"})
        self.assertEqual({j.skill for j in jobs}, {"cpq"})


class KeyLookupTest(unittest.TestCase):
    def test_fixture_key_json_fallback_is_fingerprinted(self):
        self.assertEqual(rs.find_key(TINY, "tinmarsh"), os.path.join(TINY, "key.json"))
        self.assertIsNone(rs.find_key(TINY, "otherco"))


class ExecuteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def run_job(self, code, timeout=30):
        job = rs.Job("acme", "data-audit", "main", [[sys.executable, "-c", code]])
        job.timeout = timeout
        return rs.execute(job, self.tmp.name)

    def test_exit_code_traceback_and_logs_recorded(self):
        rec = self.run_job("import sys; print('{\"error\": \"bad input\"}'); sys.exit(1)")
        self.assertEqual((rec["exit_code"], rec["traceback"], rec["timed_out"]), (1, False, False))
        folder = os.path.join(self.tmp.name, "acme", "data-audit", "main")
        with open(os.path.join(folder, "run.stdout.txt"), encoding="utf-8") as fh:
            self.assertIn("bad input", fh.read())
        with open(os.path.join(folder, "run.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["exit_code"], 1)
        rec = self.run_job("raise ValueError('boom')")
        self.assertTrue(rec["traceback"])

    def test_timeout_kills_and_records_124(self):
        rec = self.run_job("import time; time.sleep(30)", timeout=0.5)
        self.assertEqual((rec["exit_code"], rec["timed_out"]), (124, True))

    def test_node_stack_trace_is_a_traceback(self):
        self.assertTrue(rs.TRACEBACK_RE.search("Error: x\n    at main (/a/b/parse.ts:10:5)\n"))
        self.assertFalse(rs.TRACEBACK_RE.search('{"error": "not a readable PDF"}'))


class TinyFixtureRunTest(unittest.TestCase):
    """Two real skills on the hand-made tiny export, twice: identical files except runtimes."""

    def test_changed_pack_never_produces_a_gradable_manifest(self):
        with tempfile.TemporaryDirectory() as out, redirect_stderr(io.StringIO()) as stderr:
            with patch.object(rs, "pack_sha", side_effect=["before", "after"]), patch.object(rs, "run_all", return_value=[]):
                with self.assertRaises(SystemExit) as failure:
                    rs.main(["--run-id", "changed", "--data", os.path.join(TINY, "data"), "--keys", TINY,
                             "--out", out, "--skills", "pipeline-forecast"])
            self.assertEqual(failure.exception.code, 2)
            self.assertIn("changed during the run", stderr.getvalue())
            self.assertFalse(os.path.exists(os.path.join(out, "changed", "manifest.json")))

    def test_deterministic_outputs(self):
        if not os.path.isdir(os.path.join(TINY, "data", "tinmarsh")):
            self.skipTest("tiny export missing")
        with tempfile.TemporaryDirectory() as out:
            trees = []
            for rid in ("a", "b"):
                with redirect_stdout(io.StringIO()):
                    rs.main(["--run-id", rid, "--data", os.path.join(TINY, "data"), "--keys", TINY, "--out", out,
                             "--skills", "pipeline-forecast,renewals", "--workers", "2"])
                files = {}
                for dp, _, fs in os.walk(os.path.join(out, rid)):
                    for f in fs:
                        p = os.path.join(dp, f)
                        with open(p, "rb") as fh:
                            raw = fh.read()
                        if f in ("run.json", "manifest.json"):
                            d = json.loads(raw)
                            for k in ("runtime_s", "wall_time_s", "steps", "jobs", "run_id"):
                                d.pop(k, None)
                            raw = json.dumps(d, sort_keys=True).encode()
                        if f == "run.stdout.txt":
                            raw = raw.replace(f"/{rid}/".encode(), b"/RID/")
                        files[os.path.relpath(p, os.path.join(out, rid))] = raw
                trees.append(files)
            self.assertEqual(sorted(trees[0]), sorted(trees[1]))
            diff = [k for k in trees[0] if trees[0][k] != trees[1][k]]
            self.assertEqual(diff, [])
            self.assertIn("tinmarsh/pipeline-forecast/main/deal_risks.csv", trees[0])


if __name__ == "__main__":
    unittest.main()
