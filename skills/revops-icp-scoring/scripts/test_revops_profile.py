#!/usr/bin/env python3
"""revops_profile.py: reading a company profile, telling which checks fired, and the report section.
Shared by copy with revops_profile.py, so it uses only synthetic guidance and passes in any skill."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import case_match  # noqa: E402
import revops_profile as rp  # noqa: E402

GUIDANCE = {
    "skill": "revops-example",
    "failure_modes": [
        {"slug": "a", "title": "Problem A", "page": "failure-modes/a.md",
         "checks": [{"file": "findings.csv", "kind": "csv", "match": {"check": "a_*"}}],
         "by_segment": [{"segments": ["enterprise"], "text": "Enterprise line for A."},
                        {"segments": ["smb", "plg"], "text": "Small and product-led line for A."}],
         "areas": [{"page": "areas/x.md", "title": "X",
                    "by_segment": [{"segments": ["enterprise", "field-sales"], "text": "Area line, enterprise."},
                                   {"segments": ["usage-based"], "text": "Area line, usage."}]}],
         "cases": ["cases/big.md", "cases/small.md"]},
        {"slug": "b", "title": "Problem B", "page": "failure-modes/b.md",
         "checks": [{"file": "summary.json", "kind": "json", "path": "counts.b"}],
         "by_segment": [{"segments": ["enterprise"], "text": "Enterprise line for B."}],
         "areas": [], "cases": []},
    ],
    "cases": {
        "cases/big.md": {"title": "Big co", "profile": {"size": "enterprise", "motion": "field-sales"},
                         "transfer": {"carries": "Written rules carry.", "specific": "Very large.",
                                      "adapt": "Start with one rule."}},
        "cases/small.md": {"title": "Small co", "profile": {"size": "smb", "model": "usage-based"},
                           "transfer": {"carries": "Thresholds carry.", "specific": "Card payments.",
                                        "adapt": "n/a"}},
    },
}
ENTERPRISE = {"company": "Big buyer", "segments": {"size": "enterprise", "sales_motion": ["field-sales"]}}
SMALL = {"segments": {"stage": "smb", "pricing": "usage-based", "motion": "plg"}}


class Read(unittest.TestCase):
    def test_audit_shape_with_aliases_and_audit_keys(self):
        p = rp.read(dict(ENTERPRISE, notes="x", skip_questions={}, revenue_unit="ARR", fiscal_year_start_month=2))
        self.assertEqual(p["shape"], "audit")
        self.assertEqual(p["client"], {"size": ["enterprise"], "motion": ["field-sales"]})
        self.assertEqual(p["company"], "Big buyer")
        self.assertIn("model", p["not_given"])

    def test_unknown_axis_value_and_key_are_errors_not_guesses(self):
        with self.assertRaises(rp.ProfileError) as e:
            rp.read({"segments": {"size": "huge", "colour": "red"}, "industry": "x"})
        text = " ".join(e.exception.errors)
        for bit in ("'colour'", "'huge'", "'industry'"):
            self.assertIn(bit, text)

    def test_renewals_shape_maps_and_names_what_it_drops(self):
        p = rp.read({"pricing": "hybrid", "motion": "sales-led", "segment": "mid-market", "product": "api",
                     "signals": {}, "segments": {"Enterprise": {"labels": ["ENT"]}}})
        self.assertEqual(p["shape"], "renewals")
        self.assertEqual(p["client"], {"size": ["mid-market"], "model": ["hybrid-pricing"],
                                       "offering": ["api-product"]})
        self.assertEqual(len(p["dropped"]), 1)
        self.assertIn("sales-led", p["dropped"][0])

    def test_renewals_segments_block_is_not_the_audit_shape(self):
        self.assertFalse(rp.is_audit_shape({"segments": {"Enterprise": {"weights": "start"}}}))
        self.assertTrue(rp.is_audit_shape({"segments": {"size": ["smb", "mid-market"]}}))

    def test_a_null_axis_is_left_out_as_the_audit_does(self):
        p = rp.read({"segments": {"size": "smb", "motion": None}})
        self.assertEqual(p["shape"], "audit")
        self.assertEqual(p["client"], {"size": ["smb"]})
        self.assertIn("motion", p["not_given"])
        none = rp.read({"company": "Acme", "segments": {"size": None, "motion": [None, ""]}})
        self.assertEqual((none["shape"], none["client"]), ("audit", {}))

    def test_titles_paths_and_null_list_items_read_as_the_audit_reads_them(self):
        p = rp.read({"segments": {"size": "Mid-market", "motion": ["plg", None],
                                  "pricing_model": "/segments/usage-based.md", "offering": "segments/api-product.md",
                                  "deal_complexity": " Simple deals "}})
        self.assertEqual(p["client"], {"size": ["mid-market"], "motion": ["plg"], "model": ["usage-based"],
                                       "offering": ["api-product"], "complexity": ["simple-deal"]})
        with self.assertRaises(rp.ProfileError) as e:
            rp.read({"segments": {"size": "segments/huge.md"}})
        self.assertIn("segments/huge.md", str(e.exception))

    def test_nothing_readable_is_an_error(self):
        for raw in ([], {}, {"motion": "sales-led"}, {"company": "x"}):
            with self.assertRaises(rp.ProfileError):
                rp.read(raw)

    def test_segment_table_axes_are_case_match_axes(self):
        self.assertEqual(set(rp.SEG_AXIS.values()), set(case_match.AXES))
        for table in rp.RENEWALS_MAP.values():
            self.assertTrue(set(table.values()) <= set(rp.SEGMENTS))


class Tailor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def write(self, name, text):
        with open(os.path.join(self.tmp, name), "w", encoding="utf-8") as fh:
            fh.write(text)

    def test_fired_reads_csv_json_and_json_list(self):
        self.write("findings.csv", "check,id\na_slow,1\n")
        self.write("summary.json", json.dumps({"counts": {"b": 0}, "findings": [{"id": "X-1"}]}))
        self.assertTrue(rp.fired(self.tmp, {"file": "findings.csv", "kind": "csv", "match": {"check": "a_*"}}))
        self.assertFalse(rp.fired(self.tmp, {"file": "summary.json", "kind": "json", "path": "counts.b"}))
        self.assertTrue(rp.fired(self.tmp, {"file": "summary.json", "kind": "json_list", "path": "findings",
                                            "match": {"id": "X-1"}}))
        self.assertFalse(rp.fired(self.tmp, {"file": "missing.csv", "kind": "csv"}))

    def test_two_profiles_lead_differently(self):
        big = rp.tailor(rp.read(ENTERPRISE), GUIDANCE)
        small = rp.tailor(rp.read(SMALL), GUIDANCE)
        self.assertEqual(big["lines"][0]["text"], "Enterprise line for A.")
        self.assertEqual(small["lines"][0]["text"], "Small and product-led line for A.")
        self.assertEqual(big["cases"][0]["title"], "Big co")
        self.assertEqual(small["cases"][0]["title"], "Small co")
        self.assertNotIn("Enterprise line for B.", [x["text"] for x in small["lines"]])

    def test_what_the_run_found_leads(self):
        self.write("summary.json", json.dumps({"counts": {"b": 3}}))
        r = rp.tailor(rp.read(ENTERPRISE), GUIDANCE, self.tmp)
        self.assertEqual(r["found"], ["Problem B"])
        self.assertEqual(r["lines"][0]["text"], "Enterprise line for B.")
        self.assertTrue(r["lines"][0]["found"])

    def test_no_shared_axis_means_no_closest_case(self):
        r = rp.tailor(rp.read({"segments": {"offering": "physical-product"}}), GUIDANCE)
        self.assertEqual(r["cases"], [])
        self.assertEqual(r["lines"], [])
        self.assertIn("no line for this company's segments", " ".join(r["adapted"]))

    def test_apply_leaves_the_run_alone_when_no_segment_is_known(self):
        out = os.path.join(self.tmp, "out")
        os.makedirs(out)
        with open(os.path.join(out, "report.md"), "w") as fh:
            fh.write("# Example report\n\nBody.\n")
        self.assertIsNone(rp.apply(rp.read({"segments": {"size": None}}), out, os.path.join(self.tmp, "x.py")))
        with open(os.path.join(out, "report.md")) as fh:
            self.assertEqual(fh.read(), "# Example report\n\nBody.\n")
        self.assertEqual(os.listdir(out), ["report.md"])

    def test_apply_puts_the_section_under_the_title_and_writes_json(self):
        os.makedirs(os.path.join(self.tmp, "skill", "scripts"))
        os.makedirs(os.path.join(self.tmp, "skill", "references"))
        with open(os.path.join(self.tmp, "skill", "references", "profile-guidance.json"), "w") as fh:
            json.dump(GUIDANCE, fh)
        out = os.path.join(self.tmp, "out")
        os.makedirs(out)
        with open(os.path.join(out, "report.md"), "w") as fh:
            fh.write("# Example report\n\nBody.\n")
        rp.apply(rp.read(ENTERPRISE), out, os.path.join(self.tmp, "skill", "scripts", "x.py"))
        with open(os.path.join(out, "report.md")) as fh:
            text = fh.read()
        self.assertTrue(text.startswith("# Example report\n\n## For a company like this\n\nProfile: Big buyer: "))
        self.assertTrue(text.endswith("\n\nBody.\n"))
        self.assertIn("Closest worked case for Problem A: Big co", text)
        self.assertIn("What was adapted:", text)
        self.assertNotIn("exactly", text)
        with open(os.path.join(out, rp.OUT_FILE)) as fh:
            self.assertEqual(json.load(fh)["profile"]["client"]["size"], ["enterprise"])


if __name__ == "__main__":
    unittest.main()
