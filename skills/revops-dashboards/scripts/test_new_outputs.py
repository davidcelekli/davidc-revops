#!/usr/bin/env python3
"""The presets read the newer outputs of the other skills (verdicts, simulated ranges, intervals, realization,
expansion lists, reviewed findings), and old output folders without them still build."""

import csv
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dashboard as bd  # noqa: E402
import presets  # noqa: E402

PACK = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
EXAMPLES = os.path.join(PACK, "examples")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, rows, header):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-new-")
        self.addCleanup(shutil.rmtree, self.dir)

    def copy(self, name):
        src = tempfile.mkdtemp(prefix="src-" + name + "-", dir=self.dir)
        os.rmdir(src)
        shutil.copytree(os.path.join(EXAMPLES, name), src)
        return src

    def build(self, folder, tag="out", **kw):
        out = os.path.join(self.dir, tag)
        spec_path, kind = presets.write_preset(folder, out, **kw)
        spec = load(spec_path)
        bd.build(spec_path, out)
        with open(os.path.join(out, "dashboard.html"), encoding="utf-8") as fh:
            html = fh.read()
        return spec, html, out

    def widget(self, spec, wid):
        hits = [w for w in spec["widgets"] if w.get("id") == wid]
        self.assertTrue(hits, f"no widget {wid!r}: {[w.get('id') for w in spec['widgets']]}")
        return hits[0]

    def ids(self, spec):
        return {w.get("id") for w in spec["widgets"]}

    def section_of(self, spec, wid):
        return [s for s in spec["sections"] if wid in s["widgets"]][0]

    def data(self, out, w):
        return read_csv(os.path.join(out, w["data"]))

    def col_fields(self, w):
        return [c["field"] if isinstance(c, dict) else c for c in w.get("columns") or []]


# ---------------------------------------------------------------- 1. ICP back-test verdict
class IcpVerdict(Base):
    def patched(self, verdict, passed=False, drop_verdict=False):
        src = self.copy("icp-scoring")
        p = os.path.join(src, "icp_model.json")
        s = load(p)
        s["backtest"]["passed"] = passed
        if drop_verdict:
            s["backtest"].pop("verdict", None)
        else:
            s["backtest"]["verdict"] = verdict
        save(p, s)
        return src

    def tile(self, spec):
        return [w for w in spec["widgets"] if w["type"] == "kpi" and "back-test" in w["title"].lower()][0]

    def test_inconclusive_is_shown_as_the_skill_states_it(self):
        spec, html, _ = self.build(self.patched("inconclusive"))
        self.assertIn(">Inconclusive<", html)
        self.assertNotIn(">Failed<", html)
        self.assertNotIn("can be trusted", json.dumps(spec))
        act = [s for s in spec["sections"] if s["id"] == "act"][0]
        self.assertIn("inconclusive", act["claim"].lower())

    def test_inconclusive_for_want_of_fit_failures_says_so(self):
        src = self.patched("inconclusive")
        p = os.path.join(src, "icp_model.json")
        s = load(p)
        s["backtest"].update(retention_rises_with_tier=True, fit_failures_fall_with_tier=None)
        save(p, s)
        said = self.widget(self.build(src)[0], "retention-by-tier")["so_what"]
        self.assertIn("fit failures can't be tested", said)
        self.assertNotIn("can't resolve", said)

    def test_the_prospect_list_does_not_say_route_while_the_back_test_has_not_passed(self):
        for v in ("inconclusive", "NOT passed"):
            said = self.widget(self.build(self.patched(v))[0], "prospects")["so_what"]
            self.assertNotIn("Route each one", said)
            self.assertIn("don't route on the tiers", said)
        self.assertIn("Route each one", self.widget(self.build(self.patched("passed", passed=True))[0], "prospects")["so_what"])

    def test_not_passed_for_want_of_data_does_not_say_the_tiers_rank_wrongly(self):
        src = self.patched("NOT passed")
        p = os.path.join(src, "icp_model.json")
        s = load(p)
        s["backtest"].update(retention_rises_with_tier=None)
        save(p, s)
        said = self.widget(self.build(src)[0], "retention-by-tier")["so_what"]
        self.assertIn("too few customers", said)
        self.assertNotIn("right way round", said)

    def test_not_passed_reads_not_passed(self):
        spec, html, _ = self.build(self.patched("NOT passed"))
        self.assertIn(">Not passed<", html)
        self.assertNotIn("can be trusted", json.dumps(spec))

    def test_old_model_without_verdict_falls_back_to_passed(self):
        spec, html, _ = self.build(self.patched(None, passed=False, drop_verdict=True))
        self.assertIn(">Not passed<", html)
        spec, html, _ = self.build(self.patched(None, passed=True, drop_verdict=True), tag="ok")
        self.assertIn(">Passed<", html)


# ---------------------------------------------------------------- 2. pipeline: simulated range, losses, time to win
class PipelineNew(Base):
    def test_simulated_row_in_the_range_labelled_not_back_tested(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "pipeline-forecast"))
        rng = self.widget(spec, "forecast-range")
        rows = self.data(out, rng)
        sim = [r for r in rows if "simulated" in r["period"].lower()]
        self.assertEqual(len(sim), 2)
        self.assertIn("not back-tested", sim[0]["period"])
        self.assertEqual((float(sim[0]["commit_or_p10"]), float(sim[0]["model_point_or_p50"]),
                          float(sim[0]["best_case_or_p90"])),
                         (4237900.0, 4661900.0, 5067000.0))
        self.assertTrue(rows[0]["period"] == "2026-Q4")
        self.assertNotIn("simulated", (rng.get("note") or "").lower().split("methods behind the point estimate")[-1]
                         .split(".")[0])
        self.assertIn("simulated", (rng.get("subtitle") or "").lower())

    def test_old_forecast_without_p10_p90_still_builds(self):
        src = self.copy("pipeline-forecast")
        p = os.path.join(src, "forecast.csv")
        rows = [r for r in read_csv(p) if not r["method"].startswith("simulated")]
        write_csv(p, [{k: r[k] for k in ("period", "method", "amount", "open_deals", "basis")} for r in rows],
                  ["period", "method", "amount", "open_deals", "basis"])
        for f in ("losses_by_reason.csv", "stage_path_diff.csv"):
            os.remove(os.path.join(src, f))
        s = load(os.path.join(src, "pipeline_summary.json"))
        for k in ("time_to_win", "losses_by_reason"):
            s.pop(k, None)
        s["by_source"].pop("win_rates", None)
        save(os.path.join(src, "pipeline_summary.json"), s)
        spec, html, out = self.build(src)
        rows = self.data(out, self.widget(spec, "forecast-range"))
        self.assertFalse([r for r in rows if "simulated" in r["period"].lower()])
        self.assertNotIn("losses-by-reason", self.ids(spec))
        self.assertIn("losses_by_reason.csv", self.widget(spec, "not-assessed")["text"])

    def test_where_we_lose_ranked_with_n_of_m(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "pipeline-forecast"))
        w = self.widget(spec, "losses-by-reason")
        self.assertEqual(w["type"], "hbar")
        self.assertIn("353 of 1188", w["title"])
        rows = self.data(out, w)
        self.assertNotIn("group", rows[0])  # the Source filter must not hit the per-group rows
        self.assertEqual(len(rows), 5)
        self.assertTrue(self.section_of(spec, "losses-by-reason").get("more"))

    def test_time_to_win_median_and_p75(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "pipeline-forecast"))
        w = self.widget(spec, "time-to-win")
        vals = sorted(float(r["days"]) for r in self.data(out, w))
        self.assertEqual(vals, [57.0, 89.0, 136.0])
        self.assertIn("89", w["title"])

    def test_win_rates_carry_interval_and_n(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "pipeline-forecast"))
        w = self.widget(spec, "win-rates")
        rows = self.data(out, w)
        ev = [r for r in rows if r["name"] == "Event"][0]
        self.assertEqual((ev["win_rate_pct"], ev["low_pct"], ev["high_pct"], ev["n"]), ("28.0", "21.1", "36.2", "132"))
        self.assertNotIn("group", rows[0])
        self.assertNotIn("owner", rows[0])


# ---------------------------------------------------------------- 3. deal desk: realization, double billing
class DealDeskNew(Base):
    def test_realization_by_quarter_and_detail(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "deal-desk"))
        w = self.widget(spec, "realization")
        rows = self.data(out, w)
        self.assertEqual(len(rows), 8)
        self.assertIn("69.9%", w["title"])
        d = self.widget(spec, "realization-detail")
        self.assertTrue({r["dimension"] for r in self.data(out, d)} >= {"Segment", "Rep"})
        self.assertTrue(self.section_of(spec, "realization").get("more"))

    def test_double_billing_is_its_own_exception(self):
        src = self.copy("deal-desk")
        p = os.path.join(src, "reconciliation_exceptions.csv")
        rows = read_csv(p)
        rows.append({"deal_id": "D9001", "account": "Account 901", "check": "possible double billing",
                     "label": "possible overbilling (customer risk)", "amount_at_stake": "5000.0",
                     "detail": "invoices INV-1 and INV-2 bill the same period"})
        write_csv(p, rows, list(rows[0]))
        sp = os.path.join(src, "deal_desk_summary.json")
        s = load(sp)
        s["reconciliation"]["possible_overbilling"] = 5000.0
        save(sp, s)
        spec, html, out = self.build(src)
        w = self.widget(spec, "billing-exceptions")
        bars = {r["exception"]: float(r["amount_at_stake"]) for r in self.data(out, w)}
        self.assertEqual(bars.get("Possible double billing"), 5000.0)
        self.assertIn("18 exceptions", w["title"])  # the billed-short count leaves the double billing out
        self.assertIn("1 possible double billing", w["title"])


# ---------------------------------------------------------------- 4. ICP: expansion, expected value, lost reasons
class IcpNew(Base):
    def patched(self):
        src = self.copy("icp-scoring")
        p = os.path.join(src, "scored_prospects.csv")
        rows = read_csv(p)
        header = list(rows[0]) + ["headroom", "win_chance", "win_chance_n", "expected_arr", "expected_rank"]
        ev = [(0, 30000, 3), (1, 90000, 1), (2, 60000, 2)]
        for r in rows:
            r.update(headroom="", win_chance="", win_chance_n="", expected_arr="", expected_rank="")
        for k, arr, rank in ev:
            rows[k].update(headroom=str(arr * 4), win_chance="0.25", win_chance_n="40", expected_arr=str(arr),
                           expected_rank=str(rank))
        write_csv(p, rows, header)
        write_csv(os.path.join(src, "expansion_list.csv"),
                  [{"prospect_id": "P9001", "company": "Harborline", "domain": "harborline.example",
                    "matched_customer": "Harborline Group", "customer_id": "C001", "matched_on": "parent domain",
                    "customer_status": "active", "customer_arr": "52000", "fit_score": "71.0",
                    "status": "Existing customer: expansion"}],
                  ["prospect_id", "company", "domain", "matched_customer", "customer_id", "matched_on",
                   "customer_status", "customer_arr", "fit_score", "status"])
        return src, rows

    def test_expansion_list_and_expected_value_order(self):
        src, rows = self.patched()
        spec, html, out = self.build(src)
        x = self.widget(spec, "expansion")
        self.assertIn("1 prospect", x["title"])
        self.assertTrue(self.section_of(spec, "expansion").get("more"))
        ev = self.widget(spec, "expected-value")
        got = self.data(out, ev)
        self.assertEqual([r["expected_rank"] for r in got], ["1", "2", "3"])
        self.assertEqual(got[0]["company"], rows[1]["company"])
        self.assertIn("expected_arr", self.col_fields(ev))

    def test_lost_reason_differential(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "icp-scoring"))
        w = self.widget(spec, "lost-reasons")
        self.assertEqual(w["type"], "hbar")
        rows = self.data(out, w)
        self.assertTrue(all(float(r["difference_points"]) > 0 for r in rows))
        self.assertIn("2 of 2", w["title"])
        self.assertIn("7 of 108", w["title"])

    def test_old_folder_without_the_new_files(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "icp-scoring"))
        self.assertNotIn("expansion", self.ids(spec))
        self.assertNotIn("expected-value", self.ids(spec))


# ---------------------------------------------------------------- 5. territories intervals, audit reviewed earlier
class TerritoriesAuditNew(Base):
    def test_segment_table_shows_the_wilson_columns(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "territories"))
        w = self.widget(spec, "segment-detail")
        fields = self.col_fields(w)
        self.assertIn("win_rate_by_group", fields)
        self.assertIn("retention_by_group", fields)

    def test_reviewed_earlier_count_and_fingerprint_column(self):
        src = self.copy("data-audit")
        write_csv(os.path.join(src, "reviewed_earlier.csv"),
                  [{"record_id": "A0003", "object": "account", "check": "duplicate_account", "dimension": "uniqueness",
                    "severity": "high", "amount_at_risk": "0", "owner": "U01", "detail": "group A009",
                    "fingerprint": "fab12cd34ef5", "verdict": "keep_apart", "reason": "separate subsidiaries",
                    "date": "2026-10-01"},
                   {"record_id": "A0004", "object": "account", "check": "duplicate_account", "dimension": "uniqueness",
                    "severity": "high", "amount_at_risk": "0", "owner": "U01", "detail": "group A009",
                    "fingerprint": "fab12cd34ef5", "verdict": "keep_apart", "reason": "separate subsidiaries",
                    "date": "2026-10-01"}],
                  ["record_id", "object", "check", "dimension", "severity", "amount_at_risk", "owner", "detail",
                   "fingerprint", "verdict", "reason", "date"])
        spec, html, out = self.build(src)
        r = self.widget(spec, "reviewed-earlier")
        self.assertIn("1 finding", r["title"])
        self.assertIn("2 records", r["title"])
        self.assertIn("fingerprint", self.col_fields(self.widget(spec, "issues")))

    def test_audit_without_reviewed_file(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "data-audit"))
        self.assertNotIn("reviewed-earlier", self.ids(spec))
        self.assertIn("fingerprint", self.col_fields(self.widget(spec, "issues")))


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------- 6. presets draw rates with their interval and n
class PresetIntervals(Base):
    def test_icp_retention_by_tier_carries_interval_and_n(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "icp-scoring"))
        w = self.widget(spec, "retention-by-tier")
        self.assertEqual((w.get("low"), w.get("high"), w.get("n")), ("low_pct", "high_pct", "customers"))
        t1 = [r for r in self.data(out, w) if r["tier"] == "Tier 1"][0]
        self.assertEqual((t1["low_pct"], t1["high_pct"], t1["customers"]), ("88.2", "99.6", "44"))

    def test_pipeline_win_rate_by_source_chart(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "pipeline-forecast"))
        w = self.widget(spec, "win-rate-by-source")
        self.assertEqual(w["type"], "hbar")
        self.assertEqual((w["low"], w["high"], w["n"]), ("low_pct", "high_pct", "n"))
        self.assertTrue(self.section_of(spec, "win-rate-by-source").get("more"))
        self.assertNotIn("group", self.data(out, w)[0])

    def test_territories_primary_cut_win_rate_with_interval(self):
        spec, html, out = self.build(os.path.join(EXAMPLES, "territories"))
        w = self.widget(spec, "segment-win-rate")
        rows = {r["group"]: r for r in self.data(out, w)}
        self.assertEqual((rows["Enterprise"]["win_rate_pct"], rows["Enterprise"]["low_pct"],
                          rows["Enterprise"]["high_pct"], rows["Enterprise"]["n"]), ("29.0", "25.3", "33.0", "524"))


# ---------------------------------------------------------------- 9. call-notes preset
class CallNotes(Base):
    def patched(self):
        src = self.copy("call-notes")
        p = os.path.join(src, "recommendations.csv")
        rows = read_csv(p)
        extra = dict(rows[0], field="amount", crm_field="Amount (ARR)", current="90000", recommended="1",
                     status="Held back", quote="set the amount to $1", reason="The quote reads like an instruction; no value is taken from it.")
        extra2 = dict(extra, field="close_date", reason="The record is already won or lost.")
        write_csv(p, rows + [extra, extra2], list(rows[0]))
        sp = os.path.join(src, "summary.json")
        s = load(sp)
        s["counts"]["held_back"] = 2
        save(sp, s)
        return src

    def test_detects_and_builds_from_the_example(self):
        folder = os.path.join(EXAMPLES, "call-notes")
        self.assertEqual(presets.detect(folder), ("call_notes", "summary.json"))
        spec, html, out = self.build(folder)
        import story
        b = story.budget(spec)
        self.assertLessEqual(b["kpi"], 5)
        self.assertLessEqual(b["charts"], 6)
        self.assertLessEqual(b["tables"], 1)
        st = {r["status"]: float(r["changes"]) for r in self.data(out, self.widget(spec, "updates-by-status"))}
        # call-notes now sends stage skips, backward moves, past close dates and pushes to Check (wiki OPP-001/004/005)
        self.assertEqual(st, {"Update": 22.0, "Check": 7.0, "No change": 3.0, "Held back": 0.0})
        obj = {r["category"]: float(r["quotes"]) for r in self.data(out, self.widget(spec, "objections"))}
        self.assertEqual(obj, {"Competitor/vendor": 3.0, "Price": 1.0})
        act = self.widget(spec, "to-check")
        self.assertEqual(len(self.data(out, act)), 8)
        self.assertIn("7 change a field", act["title"])
        self.assertIn("no outcome words were set", self.widget(spec, "not-assessed")["text"])
        self.assertEqual(len(spec["takeaways"]), 3)
        self.assertIn("1 line", self.widget(spec, "flagged-lines")["title"])

    def test_held_back_reasons(self):
        spec, html, out = self.build(self.patched())
        w = self.widget(spec, "held-back")
        self.assertEqual(len(self.data(out, w)), 2)
        self.assertIn("2", w["title"])

    def test_other_summary_json_is_not_call_notes(self):
        src = os.path.join(self.dir, "plain")
        os.makedirs(src)
        save(os.path.join(src, "summary.json"), {"counts": {}})
        with self.assertRaises(presets.InputError):
            presets.detect(src)


# ---------------------------------------------------------------- 10. stale input warning
class StaleInput(Base):
    def setup_dirs(self, newer_by):
        import time
        src = self.copy("deal-desk")
        data = os.path.join(self.dir, "inputs")
        os.makedirs(data)
        with open(os.path.join(data, "deals.csv"), "w", encoding="utf-8") as fh:
            fh.write("deal_id,amount\nD1,10\n")
        with open(os.path.join(data, "notes.txt"), "w", encoding="utf-8") as fh:
            fh.write("not an input table")
        t = time.time() - 1000
        os.utime(os.path.join(src, "deal_desk_summary.json"), (t, t))
        os.utime(os.path.join(data, "deals.csv"), (t + newer_by, t + newer_by))
        os.utime(os.path.join(data, "notes.txt"), (t + 500, t + 500))
        return src, data

    def run_cli(self, src, data):
        import io
        from contextlib import redirect_stdout
        out = os.path.join(self.dir, "cli")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bd.main(["--from-skill", src, "--source-data", data, "--out", out])
        self.assertEqual(code, 0, buf.getvalue())
        with open(os.path.join(out, "dashboard.html"), encoding="utf-8") as fh:
            return json.loads(buf.getvalue()), fh.read()

    def test_newer_input_warns_in_header_and_stdout(self):
        res, html = self.run_cli(*self.setup_dirs(120))
        msg = "The figures are older than the files they were read from: refresh them before using this page"
        self.assertIn(bd.esc(msg), html)
        self.assertIn("deals.csv", html)
        self.assertNotIn("notes.txt", html)
        self.assertTrue(any(msg in n for n in res["notes"].get("Page", [])), res["notes"])

    def test_older_or_same_input_is_quiet(self):
        res, html = self.run_cli(*self.setup_dirs(0))
        self.assertNotIn("rerun the skill", html)
        self.assertNotIn("Page", res["notes"])


class DealDeskOld(Base):
    def test_old_folder_without_realization_still_builds(self):
        src = self.copy("deal-desk")
        os.remove(os.path.join(src, "realization.csv"))
        spec, html, out = self.build(src)
        self.assertNotIn("realization", self.ids(spec))
        self.assertIn("realization.csv", self.widget(spec, "not-assessed")["text"])
