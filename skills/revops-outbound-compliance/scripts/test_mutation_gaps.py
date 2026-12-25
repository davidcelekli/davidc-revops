"""Gaps found by tools/mutation_test.py: deliberate mistakes in outbound_compliance.py that no test noticed."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_outbound_compliance as t  # noqa: E402


class MutationGaps(unittest.TestCase):
    def test_consent_that_cannot_be_shown_cites_each_country_s_own_rule(self):
        # Flipping `J == "CA"` to `J != "CA"` cited Canada's CASL for every other country, and no test noticed.
        want = {"UK": "UK-PECR-INDIVIDUAL", "DE": "EU-EPRIVACY-CONSENT", "AU": "AU-SPAM-CONSENT", "CA": "CA-CASL-CONSENT"}
        _, _, _, s = t.run_skill([{"country": c, "consent_basis": "express", "recipient_type": "individual"}
                                  for c in want])
        for i, (country, rule) in enumerate(want.items(), start=1):
            row = s[f"R{i}"]
            self.assertIn("OC-PRV-2", row["findings"], country)
            self.assertIn(rule, row["rules"], country)
            if country != "CA":
                self.assertNotIn("CA-CASL", row["rules"], country)

    def test_a_rules_file_missing_a_numeric_threshold_is_refused(self):
        # Swapping `or` for `and` in the threshold check let a rules file with no threshold through.
        with open(t.RULES, encoding="utf-8") as fh:
            data = json.load(fh)
        for bad in (None, "five"):
            rules = json.loads(json.dumps(data))
            for r in rules["rules"]:
                if r["id"] == "GOOGLE-BULK":
                    if bad is None:
                        r.pop("threshold", None)
                    else:
                        r["threshold"] = bad
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "rules.json")
                with open(p, "w", encoding="utf-8") as fh:
                    json.dump(rules, fh)
                code, res, _, _ = t.run_skill([{"consent_basis": "express"}], extra=("--rules", p))
                self.assertNotEqual(code, 0, bad)
                self.assertIn("GOOGLE-BULK needs a numeric threshold", json.dumps(res), bad)


if __name__ == "__main__":
    unittest.main()
