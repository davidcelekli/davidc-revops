"""Lane A tests: schemas, validator, tiny fixture, outputs catalogue, roster. Run:
python3 -m unittest discover -s bench/tests -p 'test_a_*.py'
"""
import codecs
import copy
import csv
import importlib.util
import json
import os
import re
import subprocess
import sys
import unittest

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BENCH)
sys.path.insert(0, os.path.join(BENCH, "gen"))
import validate as V  # noqa: E402


def load(*parts):
    with open(os.path.join(BENCH, *parts), encoding="utf-8") as f:
        return json.load(f)


WORLD_SCHEMA = load("schema", "world.v1.json")
KEY_SCHEMA = load("schema", "key.v1.json")
OUTPUTS = load("schema", "outputs.v1.json")
TINY = load("fixtures", "tiny", "world.json")
TINY_KEY = load("fixtures", "tiny", "key.json")
ROSTER = load("roster.json")
ARCHETYPES = load("archetypes.json")


class ValidatorUnit(unittest.TestCase):
    def test_unsupported_keyword_is_a_schema_error(self):
        with self.assertRaises(V.SchemaError):
            V.validate({}, {"type": "object", "patternProperties": {}})

    def test_dangling_ref_is_a_schema_error(self):
        with self.assertRaises(V.SchemaError):
            V.validate(1, {"$ref": "#/$defs/missing"})

    def test_types_bool_is_not_integer(self):
        self.assertTrue(V.validate(True, {"type": "integer"}))
        self.assertEqual(V.validate(3, {"type": "integer"}), [])
        self.assertEqual(V.validate(3.0, {"type": "integer"}), [])
        self.assertTrue(V.validate(3.5, {"type": "integer"}))

    def test_one_of_needs_exactly_one(self):
        s = {"oneOf": [{"type": "number"}, {"type": "integer"}]}
        self.assertTrue(V.validate(2, s))  # matches both
        self.assertEqual(V.validate(2.5, s), [])

    def test_date_format_checks_calendar(self):
        s = {"type": "string", "format": "date"}
        self.assertEqual(V.validate("2026-02-28", s), [])
        self.assertTrue(V.validate("2026-02-30", s))
        self.assertTrue(V.validate("28/02/2026", s))

    def test_additional_properties_false(self):
        s = {"type": "object", "properties": {"a": {}}, "additionalProperties": False}
        self.assertTrue(V.validate({"a": 1, "b": 2}, s))

    def test_cli_exit_codes(self):
        cmd = [sys.executable, os.path.join(BENCH, "gen", "validate.py"), "--schema",
               os.path.join(BENCH, "schema", "world.v1.json"), "--refs",
               os.path.join(BENCH, "fixtures", "tiny", "world.json")]
        r = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(json.loads(r.stdout)["ok"])


class Schemas(unittest.TestCase):
    def test_schemas_use_only_supported_keywords(self):
        V.check_schema(WORLD_SCHEMA)
        V.check_schema(KEY_SCHEMA)

    def test_world_entities_are_closed(self):
        """Every object schema is closed except declared parameter bags."""
        open_ok = []

        def walk(s, path):
            if isinstance(s, dict):
                if s.get("type") == "object" and "properties" in s and s.get("additionalProperties") is not False:
                    open_ok.append(path)
                for k, v in s.items():
                    walk(v, f"{path}/{k}")
            elif isinstance(s, list):
                for i, v in enumerate(s):
                    walk(v, f"{path}/{i}")
        walk(WORLD_SCHEMA, "#")
        self.assertEqual(open_ok, [])

    def test_world_covers_design_entities(self):
        props = set(WORLD_SCHEMA["properties"])
        for name in ["company", "departments", "employees", "accounts", "contacts", "opportunities", "stage_events",
                     "activities", "close_date_changes", "snapshots", "forecast_calls", "targets", "products",
                     "price_rules", "quotes", "approvals", "contracts", "amendments", "invoices", "usage",
                     "arr_movements", "health_signals", "prospects", "territories", "documents", "calls",
                     "email_threads", "qbr", "events", "plants"]:
            self.assertIn(name, props)


class TinyFixture(unittest.TestCase):
    def test_world_valid_with_refs(self):
        self.assertEqual(V.validate(TINY, WORLD_SCHEMA), [])
        self.assertEqual(V.check_refs(TINY, WORLD_SCHEMA), [])

    def test_key_valid(self):
        self.assertEqual(V.validate(TINY_KEY, KEY_SCHEMA), [])

    def test_mutations_fail(self):
        cases = []
        w = copy.deepcopy(TINY); w["opportunities"][0]["status"] = "closed"; cases.append(("enum", w, False))
        w = copy.deepcopy(TINY); del w["accounts"][0]["domain"]; cases.append(("required", w, False))
        w = copy.deepcopy(TINY); w["contracts"][0]["surprise"] = 1; cases.append(("extra", w, False))
        w = copy.deepcopy(TINY); w["invoices"][0]["invoice_date"] = "01/01/2025"; cases.append(("date", w, False))
        w = copy.deepcopy(TINY); w["opportunities"][2]["account_id"] = "A999"; cases.append(("fk", w, True))
        w = copy.deepcopy(TINY); w["accounts"][1]["id"] = "A001"; cases.append(("dup", w, True))
        w = copy.deepcopy(TINY); w["plants"][0]["record_ids"] = ["NOPE"]; cases.append(("plant ref", w, True))
        for name, w, refs_only in cases:
            errs = V.validate(w, WORLD_SCHEMA)
            if refs_only:
                self.assertEqual(errs, [], name)
                errs = V.check_refs(w, WORLD_SCHEMA)
            self.assertTrue(errs, f"mutation {name} was not caught")

    def test_key_mutation_fails(self):
        k = copy.deepcopy(TINY_KEY)
        k["checks"][0]["locate"] = {"kind": "csv_row"}  # missing match
        self.assertTrue(V.validate(k, KEY_SCHEMA))
        k = copy.deepcopy(TINY_KEY)
        k["checks"][0]["expect"] = {"hit": True, "value": 3}
        self.assertTrue(V.validate(k, KEY_SCHEMA))

    def test_fixture_is_current_and_deterministic(self):
        spec = importlib.util.spec_from_file_location("make_tiny", os.path.join(BENCH, "fixtures", "tiny",
                                                                                "make_tiny.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        a = mod.canon(mod.build_world())
        b = mod.canon(mod.build_world())
        self.assertEqual(a, b)
        with open(os.path.join(BENCH, "fixtures", "tiny", "world.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), a, "world.json is stale: rerun make_tiny.py")
        import hashlib
        self.assertEqual(TINY_KEY["world_fingerprint"], hashlib.sha256(a.encode("utf-8")).hexdigest())

    def test_snapshots_follow_replay_rule(self):
        # O003 amount changed 30000 -> 36000 on 2026-10-01: every November snapshot shows 36000 and the last push.
        rows = [s for s in TINY["snapshots"] if s["opportunity_id"] == "O003"]
        self.assertEqual(len(rows), 4)
        self.assertEqual({(r["amount"], r["close_date"], r["forecast_category"]) for r in rows},
                         {(36000.0, "2026-12-20", "commit")})
        # O007 created 2026-11-10: absent from the 2026-11-09 snapshot.
        self.assertNotIn(("2026-11-09", "O007"), {(s["snapshot_date"], s["opportunity_id"]) for s in TINY["snapshots"]})

    def test_stage_events_ordered_and_within_life(self):
        opps = {o["id"]: o for o in TINY["opportunities"]}
        by = {}
        for e in TINY["stage_events"]:
            by.setdefault(e["opportunity_id"], []).append(e["entered_date"])
        for oid, dates in by.items():
            self.assertEqual(dates, sorted(dates), oid)
            self.assertGreaterEqual(dates[0], opps[oid]["created_date"])
            if opps[oid]["status"] != "open":
                self.assertEqual(dates[-1], opps[oid]["close_date"], oid)

    def test_plant_margins_meet_rule(self):
        for p in TINY["plants"]:
            m = p["margin"]
            if m["direction"] in ("above", "below", "at"):
                self.assertIsNotNone(m["ratio"], p["id"])
                self.assertAlmostEqual(m["ratio"], m["value"] / m["threshold"], places=3, msg=p["id"])
            if m["direction"] == "above":
                self.assertGreaterEqual(m["ratio"], 1.3, p["id"])
            elif m["direction"] == "below":
                self.assertLessEqual(m["ratio"], 0.8, p["id"])
            elif m["direction"] == "categorical":
                self.assertIsNone(m["ratio"], p["id"])
            if m["direction"] == "at":
                self.assertEqual(m["ratio"], 1.0, p["id"])
                self.assertEqual(p["class"], "decoy", p["id"])

    def test_deal_lines_use_list_price_in_effect_at_close(self):
        prods = {p["sku"]: p for p in TINY["products"]}
        changes = sorted(TINY["price_changes"], key=lambda c: c["effective_date"])

        def price_on(sku, day):
            cs = [c for c in changes if c["sku"] == sku]
            past = [c for c in cs if c["effective_date"] <= day]
            if past:
                return past[-1]["list_price"]
            return cs[0]["old_list_price"] if cs else prods[sku]["list_price"]
        for o in TINY["opportunities"]:
            t = o["deal_terms"]
            if not t:
                continue
            for li in t["line_items"]:
                self.assertEqual(li["list_price"], price_on(li["sku"], o["close_date"]), (o["id"], li["sku"]))
            net = sum(li["quantity"] * li["net_price"] for li in t["line_items"])
            self.assertAlmostEqual(net, o["amount"], places=2, msg=o["id"])

    def test_quote_fills_every_template_variable(self):
        with open(os.path.join(REPO, "skills", "revops-cpq", "templates", "order_form.json"), encoding="utf-8") as f:
            names = set(re.findall(r"{{([a-z_.]+)}}", f.read()))
        computed = {"currency", "start_on", "end_on", "term"}
        for q in TINY["quotes"]:
            have = set(q["values"]) | {f"customer.{k}" for k in q["customer"]}
            have |= {f"client.{k}" for s in q["signatories"] if s["role"] == "client" for k in ("name", "email", "title")}
            self.assertEqual(sorted(names - computed - have), [], q["id"])

    def test_every_plant_has_a_check_and_back(self):
        plant_ids = {p["id"] for p in TINY["plants"]}
        checked = {c["plant_id"] for c in TINY_KEY["checks"] if c["plant_id"]}
        self.assertEqual(plant_ids, checked)
        ids = [c["id"] for c in TINY_KEY["checks"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_decoys_have_preconditions(self):
        for c in TINY_KEY["checks"]:
            if c["expect"].get("hit") is False:
                self.assertIn("requires", c, c["id"])

    def test_document_truth_equals_contract(self):
        doc = TINY["documents"][0]
        k = {c["id"]: c for c in TINY["contracts"]}[doc["contract_id"]]
        f = doc["expected"]["fields"]
        self.assertEqual(f["start_date"]["value"], k["start_date"])
        self.assertEqual(f["end_date"]["value"], k["end_date"])
        self.assertEqual(f["term_length"]["value"], k["term_months"])
        self.assertEqual(f["notice_period"]["value"], k["notice_days"])
        self.assertEqual(f["price_uplift_cap"]["value"], k["uplift_cap_pct"])
        self.assertEqual(f["arr"]["value"], k["annual_value"])
        # each expected field value sits in a non-deleted block on the stated page
        for dv in doc["expected"]["deleted_values"]:
            self.assertNotEqual(f[dv["field"]]["value"], dv["value"])
            self.assertTrue(any(b["field"] == dv["field"] and b["value"] == dv["value"] and b["redline"] == "deleted"
                                for p in doc["pages"] for b in p["blocks"]))
        for name, fv in f.items():
            page = doc["pages"][fv["page"] - 1]
            hits = [b for b in page["blocks"] if b["field"] == name and b["redline"] != "deleted"
                    and b["value"] == fv["value"]]
            self.assertTrue(hits, name)

    def test_call_and_email_quotes_are_verbatim(self):
        for call in TINY["calls"]:
            text = "\n".join(line["text"] for line in call["lines"])
            for fact in call["facts"]:
                self.assertIn(fact["quote"], text)
        for th in TINY["email_threads"]:
            for fact in th["facts"]:
                msg = th["messages"][fact["message"] - 1]
                where = msg["body"] if fact["polarity"] != "quoted_history" else [
                    line for q in msg["quoted_history"] for line in q["lines"]]
                self.assertIn(fact["quote"], "\n".join(where))
                if fact["polarity"] == "quoted_history":
                    self.assertNotIn(fact["quote"], "\n".join(msg["body"]))

    def test_privacy(self):
        text = json.dumps(TINY) + json.dumps(ROSTER)
        for word in [codecs.decode(w, "rot13") for w in ("oenvabf", "soenva", "sveroenva")]:  # forbidden names
            self.assertNotIn(word, text.lower())
        for email in re.findall(r"[\w.+-]+@([\w.-]+)", json.dumps(TINY)):
            self.assertTrue(email.endswith(".example") or email in ROSTER["designated_free_mail_domains"], email)


def _live_columns(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return next(csv.reader(fh))


def _catalogue_run(skill, run):
    runs = OUTPUTS["skills"][skill]
    if run in runs:
        return [runs[run]]
    placeholders = [r for name, r in runs.items() if name.startswith("<")]
    if skill == "cpq" and run != "catalogue":
        return placeholders
    if skill in ("doc-extract", "dashboards"):
        return placeholders
    return []


def _locate_names(loc):
    names = set()
    for k in ("match", "match_ci", "regex"):
        names |= set(loc.get(k, {}))
    if loc.get("kind") == "csv_row" and "field" in loc:
        names.add(loc["field"])
    return names


class OutputsCatalogue(unittest.TestCase):
    def test_catalogue_matches_examples(self):
        for skill, runs in OUTPUTS["skills"].items():
            for run, entry in runs.items():
                if not entry["example_dir"]:
                    continue
                for fname, f in entry["files"].items():
                    p = os.path.join(REPO, entry["example_dir"], fname)
                    self.assertTrue(os.path.exists(p), p)
                    # examples/ is regenerated by other sessions: id columns must still exist (additive drift
                    # is fine; rebuild the catalogue to refresh the snapshot lists).
                    if f["format"] == "csv":
                        self.assertTrue(set(f["id_columns"]) <= set(_live_columns(p)), p)
                    elif f["format"] == "json":
                        with open(p, encoding="utf-8") as fh:
                            self.assertTrue(isinstance(json.load(fh), dict), p)

    def test_tiny_key_names_exist_in_real_outputs(self):
        for c in TINY_KEY["checks"]:
            entries = _catalogue_run(c["skill"], c["run"])
            self.assertTrue(entries, f"{c['id']}: run {c['run']} unknown for {c['skill']}")
            files = {}
            for e in entries:
                files.update(e["files"])
            self.assertIn(c["output_file"], files, c["id"])
            f = files[c["output_file"]]
            ex_dir = [e["example_dir"] for e in entries if c["output_file"] in e["files"]][0]
            for loc in [c["locate"]] + ([c["requires"]] if "requires" in c else []):
                if not ex_dir:
                    continue
                p = os.path.join(REPO, ex_dir, c["output_file"])
                if loc["kind"] == "csv_row":
                    self.assertTrue(_locate_names(loc) <= set(_live_columns(p)), (c["id"], _locate_names(loc)))
                elif loc["kind"] in ("json_value", "json_contains", "json_find"):
                    with open(p, encoding="utf-8") as fh:
                        self.assertIn(loc["pointer"].split("/")[1], json.load(fh), c["id"])

    def test_json_pointers_resolve_in_examples(self):
        """Deep pointers used by the tiny key exist in the example outputs."""
        ex = {
            ("renewals", "/traps/missed_window"): "examples/renewals/renewals_summary.json",
            ("doc-extract", "/ignored_on_instruction_like_lines"): "examples/doc-extract/order_form_pdf/fields.json",
            ("doc-extract", "/fields"): "examples/doc-extract/order_form_pdf/fields.json",
            ("cpq", "/status"): "examples/cpq/three_year/quote/priced_quote.json",
        }
        for c in TINY_KEY["checks"]:
            loc = c["locate"]
            if "pointer" not in loc:
                continue
            with open(os.path.join(REPO, ex[(c["skill"], loc["pointer"])]), encoding="utf-8") as fh:
                doc = json.load(fh)
            target = V._pointer_get(doc, loc["pointer"])
            if loc["kind"] == "json_find":
                self.assertIsInstance(target, list)
                el = [x for x in target if all(x.get(k) == v for k, v in loc["match"].items())]
                self.assertTrue(el, c["id"])
                V._pointer_get(el[0], loc["field"])


class Roster(unittest.TestCase):
    def test_roster_shape(self):
        cs = ROSTER["companies"]
        # 26 original companies, 24 tech companies, then the 50 of cohort 3 (new entries go last: plan indices seed
        # the planters)
        self.assertEqual(len(cs), 100)
        self.assertEqual(len({c["slug"] for c in cs}), 100)
        self.assertEqual([c.get("cohort") for c in cs], [None] * 50 + [3] * 50)
        total = sum(c["target_opportunities"] for c in cs)
        self.assertEqual(sum(c["target_opportunities"] for c in cs[:50]), 38000)
        self.assertTrue(12500 <= total - 38000 <= 25000, total)
        self.assertEqual(ROSTER["totals"], {"companies": 100, "target_opportunities": total})
        for c in cs:
            self.assertIn(c["archetype"], ARCHETYPES["archetypes"], c["slug"])
            # DESIGN says 4-6 kinds per company, but coverage needs >= 3 companies per motion and era for each of
            # 14 kinds; only four companies are ai_native (14 x 3 / 4 = about 10 each), so the cap is widened to 12.
            # The tech cohort's legacy era has three companies, so they carry up to 13 for it to stand on its own
            # cohort 3: the number follows revops_maturity, down to 3 for an optimised team
            self.assertTrue((3 if c.get("cohort") == 3 else 4) <= len(c["messy_kinds"]) <= 13, c["slug"])
            self.assertFalse({"dmy_dates", "mdy_dates"} <= set(c["messy_kinds"]), c["slug"])
            if "mixed_currency_column" in c["messy_kinds"]:
                self.assertGreater(len(c["currencies"]), 1, c["slug"])
            self.assertEqual(c["domain"], f"{c['slug']}.example")
            self.assertEqual(c["history_start"], f"{max(c['founded'], 2022)}-01-01")
            self.assertEqual(c["currency_tag"], "multi" if len(c["currencies"]) > 1 else "single")
            self.assertTrue(c["events"], c["slug"])
            for e in c["events"]:
                self.assertTrue(c["history_start"] <= e["date"] <= ROSTER["as_of"], e["id"])
                self.assertTrue(e["expected_traces"], e["id"])
            self.assertEqual(len(re.findall(r"[.!?](\s|$)", c["backstory"])) in (2, 3), True, c["slug"])

    def test_cohort_3_is_tagged_and_awkward_enough(self):
        wiki = os.path.join(REPO, "skills", "revops-complete-audit", "references", "wiki")
        new = [c for c in ROSTER["companies"] if c.get("cohort") == 3]
        for field, folder in (("wiki_segments", "segments"), ("wiki_cases", "cases"),
                              ("wiki_failure_modes", "failure-modes")):
            pages = {n[:-3] for n in os.listdir(os.path.join(wiki, folder)) if n.endswith(".md")}
            for c in new:
                self.assertTrue(c[field] and set(c[field]) <= pages, (c["slug"], field))
        for seg in {n[:-3] for n in os.listdir(os.path.join(wiki, "segments")) if n.endswith(".md")}:
            self.assertGreaterEqual(sum(seg in c["wiki_segments"] for c in new), 2, seg)
        self.assertGreaterEqual(sum("awkward" in c for c in new), 10)
        self.assertEqual({k for c in new for k in (e["kind"] for e in c["events"])},
                         {e["kind"] for c in ROSTER["companies"] for e in c["events"]})

    def test_slices_have_members(self):
        cs = ROSTER["companies"]
        for v, n in [("plg", 6), ("hybrid", 6)]:
            self.assertGreaterEqual(sum(1 for c in cs if c["motion"] == v), n, v)
        for k, vals in [("motion", ["plg", "sales_led", "hybrid"]), ("era", ["legacy", "scale_up", "ai_native"]),
                        ("crm_style", ["SF", "HS", "X"]), ("currency_tag", ["single", "multi"])]:
            for v in vals:
                self.assertGreaterEqual(sum(1 for c in cs if c[k] == v), 3, (k, v))

    def test_messy_kinds_known_to_world_schema(self):
        kinds = set(WORLD_SCHEMA["$defs"]["company"]["properties"]["messy"]["items"]["properties"]["kind"]["enum"])
        for c in ROSTER["companies"]:
            self.assertTrue(set(c["messy_kinds"]) <= kinds, c["slug"])

    def test_event_kinds_and_trace_skills_known_to_world_schema(self):
        ev = WORLD_SCHEMA["$defs"]["event"]["properties"]
        kinds = set(ev["kind"]["enum"])
        skills = set(ev["expected_traces"]["items"]["properties"]["skill"]["enum"])
        for c in ROSTER["companies"]:
            for e in c["events"]:
                self.assertIn(e["kind"], kinds, e["id"])
                for t in e["expected_traces"]:
                    self.assertIn(t["skill"], skills, e["id"])

    def test_archetype_bands_are_ranges(self):
        for name, a in ARCHETYPES["archetypes"].items():
            for band, (lo, hi) in a["bands"].items():
                self.assertLess(lo, hi, (name, band))


if __name__ == "__main__":
    unittest.main()
