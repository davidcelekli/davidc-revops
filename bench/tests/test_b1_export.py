"""Lane B1: exporters (bench/gen/export_*.py). Fast: exports the tiny fixture into a temp folder, no skill runs."""

import copy
import csv
import filecmp
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
PACK = os.path.dirname(BENCH)
sys.path.insert(0, os.path.join(BENCH, "gen"))
import export_all  # noqa: E402
import export_common as ec  # noqa: E402
import export_crm  # noqa: E402
import export_gtm  # noqa: E402
import export_pipeline as ep  # noqa: E402
import export_revenue as er  # noqa: E402

TINY = os.path.join(BENCH, "fixtures", "tiny", "world.json")
B1_SKILLS = ("pipeline-forecast", "deal-journeys", "data-audit", "icp-scoring", "territories", "deal-desk", "renewals")



def skill_folder(short):
    """Bench short id (frozen in keys and data) to the skill folder, renamed on 11 December 2026."""
    import run_skills
    return run_skills.RENAMED_SKILL_FOLDERS.get("revops-" + short, "revops-" + short)

def tiny(style=None, messy=None):
    w = ec.load_world(TINY)
    if style:
        w["company"]["crm_style"] = style
    if messy is not None:
        w["company"]["messy"] = messy
    return w


def export(world, root, b2=()):
    m, _ = export_all.export_world(world, root, None, b2_modules=b2)
    return m, os.path.join(root, world["company"]["slug"])


def read_csv(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    rows = list(csv.reader(io.StringIO(text)))
    return raw, rows[0], rows[1:]


def skill_fields(skill):
    """The field names a skill's config 'columns' may target, read from the skill's own alias table."""
    script = {"pipeline-forecast": "pipeline_forecast.py", "deal-journeys": "deal_journeys.py",
              "data-audit": "data_audit.py", "icp-scoring": "icp_score.py", "territories": "territories.py",
              "deal-desk": "deal_check.py", "renewals": "renewals.py"}[skill]
    path = os.path.join(PACK, "skills", skill_folder(skill), "scripts", script)
    spec = importlib.util.spec_from_file_location("b1_" + skill.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    a = mod.ALIASES
    if all(isinstance(v, dict) for v in a.values()):
        return {f for kind in a.values() for f in kind}
    return set(a)


class Exports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.manifest, cls.dir = export(tiny(), os.path.join(cls.tmp.name, "a"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_b1_skill_has_commands_and_files(self):
        for s in B1_SKILLS + ("dashboards",):
            with open(os.path.join(self.dir, s, "commands.json"), encoding="utf-8") as fh:
                runs = json.load(fh)["runs"]
            self.assertTrue(runs, s)
            for argv in runs.values():
                self.assertEqual(argv[0], "python3")
                for a in argv:
                    if a.startswith("{data}/" + s + "/"):
                        self.assertTrue(os.path.exists(os.path.join(self.dir, a[len("{data}/"):])), a)

    def test_byte_identical_twice_and_with_b2_modules(self):
        with tempfile.TemporaryDirectory() as t:
            _, again = export(tiny(), os.path.join(t, "b"))
            _, with_b2 = export(tiny(), os.path.join(t, "c"), b2=export_all.B2_MODULES)
            for s in B1_SKILLS + ("dashboards",):
                for other in (again, with_b2):
                    cmp = filecmp.dircmp(os.path.join(self.dir, s), os.path.join(other, s))
                    self.assertEqual((cmp.left_only, cmp.right_only), ([], []), s)
                    for f in cmp.common_files:
                        self.assertTrue(filecmp.cmp(os.path.join(self.dir, s, f), os.path.join(other, s, f), shallow=False),
                                        f"{s}/{f}")

    def test_meta_json_matches_the_key_fingerprint(self):
        import keys
        with open(os.path.join(self.dir, "meta.json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        w = tiny()
        self.assertEqual(meta, {"slug": "tinmarsh", "as_of": "2026-11-30", "fy_start_month": w["company"]["fy_start_month"],
                                "fiscal_year_start_month": w["company"]["fy_start_month"],
                                "world_fingerprint": keys.build_key(w)["world_fingerprint"]})

    def test_a_failing_b2_module_is_recorded_not_fatal(self):
        import types
        bad = types.ModuleType("b1_test_bad_export")
        def half_write(world, out, rng):
            os.makedirs(os.path.join(out, "call-notes", "calls"))
            return 1 / 0
        bad.export = half_write
        sys.modules["b1_test_bad_export"] = bad
        try:
            with tempfile.TemporaryDirectory() as t:
                m, d = export(tiny(), t, b2=("b1_test_bad_export",))
                self.assertEqual(m["errors"], ["b1_test_bad_export: ZeroDivisionError: division by zero"])
                self.assertTrue(os.path.isfile(os.path.join(d, "renewals", "contracts.csv")))
                self.assertFalse(os.path.exists(os.path.join(d, "call-notes")))   # no partial folder left
        finally:
            del sys.modules["b1_test_bad_export"]

    def test_rows_trace_to_world_entities(self):
        w = tiny()
        ix = ec.Index(w)
        known = {"opportunities": set(ix.opp), "accounts": set(ix.acc), "contacts": set(ix.con),
                 "contracts": set(ix.contract), "invoices": {v["id"] for v in w["invoices"]},
                 "prospects": {p["id"] for p in w["prospects"]}}
        checked = 0
        for s in B1_SKILLS:
            for name, f in self.manifest["skills"][s]["files"].items():
                tr = f["trace"]
                if not tr or tr["collection"] not in known or tr.get("derived"):
                    continue
                _, head, rows = read_csv(os.path.join(self.dir, s, name))
                col = [h.strip() for h in head].index(tr["column"])
                for r in rows:
                    if r[col]:
                        self.assertIn(r[col], known[tr["collection"]], f"{s}/{name}")
                        checked += 1
        self.assertGreater(checked, 50)

    def test_no_ground_truth_reaches_the_data(self):
        w = tiny()
        plant_ids = [p["id"] for p in w["plants"]]
        for s in B1_SKILLS + ("dashboards",):
            for root, _, files in os.walk(os.path.join(self.dir, s)):
                for f in files:
                    with open(os.path.join(root, f), "rb") as fh:
                        text = fh.read().decode("utf-8-sig", errors="replace")
                    for pid in plant_ids:
                        self.assertNotIn(pid, text, f"{s}/{f}")
                    if f.endswith(".csv"):
                        head = [ec.norm_header(h) for h in next(csv.reader(io.StringIO(text)))]
                        for bad in ec.GROUND_TRUTH_KEYS:
                            self.assertNotIn(bad, head, f"{s}/{f}")

    def test_template_columns_only(self):
        extra = {"competitor", "charge_type", "notes"}
        for s in B1_SKILLS:
            tdir = os.path.join(PACK, "skills", skill_folder(s), "templates")
            template = set()
            for f in os.listdir(tdir):
                if f.endswith(".csv"):
                    with open(os.path.join(tdir, f), encoding="utf-8") as fh:
                        template |= set(next(csv.reader(fh)))
            cfg_name = "policy.json" if s == "deal-desk" else "config.json"
            with open(os.path.join(self.dir, s, cfg_name), encoding="utf-8") as fh:
                cols = {ec.norm_header(h) for h in json.load(fh).get("columns", {})}
            for name in self.manifest["skills"][s]["files"]:
                if not name.endswith(".csv"):
                    continue
                _, head, _ = read_csv(os.path.join(self.dir, s, name))
                for h in head:
                    n = ec.norm_header(h)
                    self.assertTrue(n in template | extra or n in cols, f"{s}/{name}: {h}")

    def test_config_columns_target_fields_the_skill_reads(self):
        maps = {"pipeline-forecast": [ep.PF_OPP_FIELDS, ep.PF_STAGE_FIELDS, ep.PF_SNAP_FIELDS, ep.PF_CDH_FIELDS,
                                      ep.PF_TARGET_FIELDS, ep.PF_CALL_FIELDS],
                "deal-journeys": [ep.DJ_OPP_FIELDS, ep.DJ_STAGE_FIELDS, ep.DJ_ACT_FIELDS, ep.DJ_ROLE_FIELDS],
                "data-audit": [export_crm.OPP_FIELDS, export_crm.ACC_FIELDS, export_crm.CON_FIELDS, export_crm.ROLE_FIELDS,
                               export_crm.FIELD_FIELDS, export_crm.USER_FIELDS, export_crm.STAGE_FIELDS,
                               export_crm.TRUSTED_FIELDS],
                "icp-scoring": [export_gtm.CUST_FIELDS, export_gtm.LOST_FIELDS, export_gtm.PROS_FIELDS],
                "territories": [export_gtm.TR_ACC_FIELDS, export_gtm.TR_REP_FIELDS, export_gtm.TR_HIST_FIELDS],
                "deal-desk": [er.DEAL_FIELDS, er.BOOK_FIELDS, er.INV_FIELDS, er.AMD_FIELDS],
                "renewals": [er.CON_FIELDS, er.MOV_FIELDS, er.SIG_FIELDS, er.RCON_FIELDS]}
        for s, ms in maps.items():
            fields = skill_fields(s)
            for m in ms:
                for col, f in m.items():
                    if f is not None:
                        self.assertIn(f, fields, f"{s}: {col} -> {f}")


class Styles(unittest.TestCase):
    def test_x_style_headers_need_config_columns(self):
        with tempfile.TemporaryDirectory() as t:
            _, d = export(tiny(style="X"), t)
            _, head, _ = read_csv(os.path.join(d, "pipeline-forecast", "opportunities.csv"))
            self.assertEqual(head[:3], ["Opp Ref", "Customer Acct", "Seller"])
            with open(os.path.join(d, "pipeline-forecast", "config.json"), encoding="utf-8") as fh:
                cfg = json.load(fh)
            self.assertEqual(cfg["columns"]["Opp Ref"], "id")
            self.assertEqual(cfg["stage_order"], ["Discovery", "Qualified", "Proposal", "Negotiation"])
            with open(os.path.join(d, "deal-desk", "policy.json"), encoding="utf-8") as fh:
                pol = json.load(fh)
            self.assertEqual(pol["stage_values"]["Closed Won"], "won")
            self.assertEqual(pol["columns"]["Bill No"], "invoice_id")

    def test_one_header_never_maps_to_two_fields(self):
        for style in ("SF", "HS", "X"):
            for messy in ([], [{"kind": "crm_headers", "params": {}, "skills": list(B1_SKILLS)}]):
                with tempfile.TemporaryDirectory() as t:
                    _, d = export(tiny(style=style, messy=messy), t)
                    for s in B1_SKILLS:
                        name = "policy.json" if s == "deal-desk" else "config.json"
                        with open(os.path.join(d, s, name), encoding="utf-8") as fh:
                            cols = json.load(fh).get("columns", {})
                        seen = {}
                        for h, f in cols.items():
                            self.assertEqual(seen.setdefault(ec.norm_header(h), f), f, f"{style} {s} {h}")


class Messy(unittest.TestCase):
    def test_tiny_declared_kinds(self):
        with tempfile.TemporaryDirectory() as t:
            m, d = export(tiny(), t)
            raw, _, _ = read_csv(os.path.join(d, "pipeline-forecast", "opportunities.csv"))
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            _, head, rows = read_csv(os.path.join(d, "deal-desk", "invoices.csv"))
            r = dict(zip(head, rows[0]))
            self.assertEqual((r["Invoice Date"], r["Period Start"], r["Amount"]), ("01/01/2025", "2025-01-01", "CA$48000"))
            self.assertEqual(m["skills"]["deal-desk"]["messy_applied"]["dmy_dates"], ["invoices.csv"])
            raw, _, _ = read_csv(os.path.join(d, "renewals", "contracts.csv"))
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))

    def test_dmy_export_sets_deal_desk_date_order_unless_a_plant_tests_detection(self):
        with tempfile.TemporaryDirectory() as t:
            _, d = export(tiny(), t)
            with open(os.path.join(d, "deal-desk", "policy.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["date_order"], "dmy")
        w = tiny()
        w["plants"].append({"id": "tinmarsh-DD-dates-01", "skill": "deal-desk", "finding_type": "messy_dmy_dates",
                            "class": "messy", "record_ids": [], "messy_kind": "dmy_dates", "archetype_tags": [],
                            "expected": {"handling": "DD/MM dates read by auto-detection", "hit": True, "value": None,
                                         "output_hint": "exit code 0", "known_gap": None}, "margin": {}})
        with tempfile.TemporaryDirectory() as t:
            _, d = export(w, t)
            with open(os.path.join(d, "deal-desk", "policy.json"), encoding="utf-8") as fh:
                self.assertNotIn("date_order", json.load(fh))
        with tempfile.TemporaryDirectory() as t:
            _, d = export(tiny(messy=[]), t)
            with open(os.path.join(d, "deal-desk", "policy.json"), encoding="utf-8") as fh:
                self.assertNotIn("date_order", json.load(fh))

    def test_kinds_apply_only_to_named_skills_with_params(self):
        messy = [{"kind": "fraction_discounts", "params": {}, "skills": ["deal-desk"]},
                 {"kind": "thousands_separators", "params": {}, "skills": ["renewals"]},
                 {"kind": "duplicate_ids", "params": {"record_ids": ["O003"]}, "skills": ["pipeline-forecast"]},
                 {"kind": "instruction_like_text", "params": {}, "skills": ["pipeline-forecast"]},
                 {"kind": "cp1252", "params": {}, "skills": ["data-audit"]}]
        with tempfile.TemporaryDirectory() as t:
            m, d = export(tiny(messy=messy), t)
            _, head, rows = read_csv(os.path.join(d, "deal-desk", "deals.csv"))
            self.assertEqual(dict(zip(head, rows[0]))["Discount %"], "0.2")
            _, head, rows = read_csv(os.path.join(d, "renewals", "contracts.csv"))
            self.assertEqual(dict(zip(head, rows[0]))["Annual Value"], "48,000")
            _, head, rows = read_csv(os.path.join(d, "pipeline-forecast", "opportunities.csv"))
            ids = [r[0] for r in rows]
            self.assertEqual(ids.count("O003"), 2)
            self.assertEqual(sum(ec.INSTRUCTION_TEXT in c for r in rows for c in r), 1)
            _, head, rows = read_csv(os.path.join(d, "pipeline-forecast", "snapshots.csv"))
            self.assertEqual(len(rows), len({tuple(r) for r in rows}))   # history files never duplicated
            self.assertEqual(m["skills"]["data-audit"]["files"]["accounts.csv"]["encoding"], "cp1252")
            _, head, rows = read_csv(os.path.join(d, "deal-journeys", "opportunities.csv"))
            self.assertEqual(len(rows), len({r[0] for r in rows}))   # not declared for deal-journeys

    def test_mixed_currency_column_writes_each_amount_in_its_currency(self):
        w = tiny(messy=[{"kind": "mixed_currency_column", "params": {}, "skills": ["pipeline-forecast"]}])
        w["company"]["currencies"] = ["CAD", "USD"]
        w["company"]["fx_to_home"] = {"CAD": 1.0, "USD": 1.35}
        o = next(o for o in w["opportunities"] if o["id"] == "O003")
        o["currency"] = "USD"
        with tempfile.TemporaryDirectory() as t:
            _, d = export(w, t)
            _, head, rows = read_csv(os.path.join(d, "pipeline-forecast", "opportunities.csv"))
            amt = {r[0]: dict(zip(head, r))["Amount"] for r in rows}
            self.assertEqual((amt["O003"], amt["O001"]), ("$36000", "CA$48000"))
        w["company"]["messy"] = []
        with tempfile.TemporaryDirectory() as t:
            _, d = export(w, t)
            _, head, rows = read_csv(os.path.join(d, "pipeline-forecast", "opportunities.csv"))
            self.assertEqual({r[0]: dict(zip(head, r))["Amount"] for r in rows}["O003"], "48600")


class Revenue(unittest.TestCase):
    def test_arr_bridge_foots(self):
        tables, cur_q = er.revenue_tables(tiny())
        self.assertEqual(cur_q, "2026-Q4")
        for q, start, new, exp, con, churn, end, net in tables["revenue_arr_bridge.csv"][1]:
            self.assertAlmostEqual(start + new + exp - con - churn, end, places=2)
            self.assertAlmostEqual(new + exp - con - churn, net, places=2)

    def test_spec_points_at_existing_files_only(self):
        with tempfile.TemporaryDirectory() as t:
            _, d = export(tiny(), t)
            with open(os.path.join(d, "dashboards", "revenue.json"), encoding="utf-8") as fh:
                spec = json.load(fh)
            for wd in spec["widgets"]:
                if wd.get("data"):
                    self.assertTrue(os.path.isfile(os.path.join(d, "dashboards", wd["data"])), wd["data"])
            self.assertNotIn("journey", json.dumps(spec["widgets"]))
            self.assertEqual(spec["as_of"], "2026-11-30")


if __name__ == "__main__":
    unittest.main()
