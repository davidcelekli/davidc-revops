"""--prep asks the person about a word the skill can't read, and not about usual ones.
Run: python3 -m unittest test_prep_questions.py (from this folder)."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def asked(**files):
    """The "To confirm" lines of prep.json for the given files ({option: rows})."""
    with tempfile.TemporaryDirectory() as d:
        args = []
        for name, rows in files.items():
            p = os.path.join(d, name + ".csv")
            with open(p, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            args += ["--" + name.replace("_", "-"), p]
        r = subprocess.run([sys.executable, os.path.join(HERE, "data_audit.py"), "--prep", *args, "--out", os.path.join(d, "prep")],
                           capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stdout + r.stderr)
        with open(os.path.join(d, "prep", "prep.md"), encoding="utf-8") as fh:
            return fh.read().split("To confirm", 1)[-1]


class Questions(unittest.TestCase):
    def ask(self, stages, column="Stage"):
        return asked(opportunities=[{"Opportunity ID": f"O{i}", "Amount": 10, column: s} for i, s in enumerate(stages)])

    def test_an_unknown_stage_is_asked_about_with_its_count(self):
        text = self.ask(["Simmering", "Simmering", "Proposal", "Closed Won"])
        self.assertIn("'Simmering' (2 deals)", text)
        self.assertNotIn("'Proposal'", text)

    def test_usual_stages_are_not(self):
        usual = ["Discovery", "Proposal", "Negotiation", "Qualified", "Demo scheduled", "Stage 3", "Closed Won", "Closed Lost"]
        text = self.ask(usual)
        for s in usual:
            self.assertNotIn(f"'{s}' (", text)

    def test_inactive_is_no_usual_word(self):
        self.assertIn("'Inactive' (1 deals)", self.ask(["Inactive", "Proposal"]))


if __name__ == "__main__":
    unittest.main()
