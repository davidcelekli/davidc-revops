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
        r = subprocess.run([sys.executable, os.path.join(HERE, "territories.py"), "--prep", *args, "--out", os.path.join(d, "prep")],
                           capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stdout + r.stderr)
        with open(os.path.join(d, "prep", "prep.md"), encoding="utf-8") as fh:
            return fh.read().split("To confirm", 1)[-1]


class Questions(unittest.TestCase):
    def ask(self, segments, outcomes=("won", "lost"), industry="Retail"):
        return asked(accounts=[{"Account ID": f"A{i}", "Owner": f"R{i}", "Employees": 50, "Industry": x}
                               for i, x in enumerate((industry, "Health"))],
                     reps=[{"Rep": f"R{i}", "Segment": s, "Quota": 100} for i, s in enumerate(segments)],
                     history=[{"Account ID": "A0", "Outcome": o, "Amount": 5} for o in outcomes])

    def test_an_unknown_rep_segment_is_asked_about(self):
        text = self.ask(["Simmering", "SMB", "Enterprise"])
        self.assertIn("'Simmering' (1 rep)", text)
        self.assertNotIn("'SMB' (", text)

    def test_a_segment_an_account_column_holds_is_known(self):
        self.assertNotIn("'Retail' (", self.ask(["Retail", "Health"]))

    def test_an_unknown_outcome_is_asked_about_a_usual_one_is_not(self):
        text = self.ask(["SMB", "Enterprise"], ("Simmering", "Simmering", "won", "Open", "Negotiation", "churned"))
        self.assertIn("'Simmering' (2 rows)", text)
        for s in ("won", "Open", "Negotiation", "churned"):
            self.assertNotIn(f"'{s}' (", text)


if __name__ == "__main__":
    unittest.main()
