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
        r = subprocess.run([sys.executable, os.path.join(HERE, "icp_score.py"), "--prep", *args, "--out", os.path.join(d, "prep")],
                           capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stdout + r.stderr)
        with open(os.path.join(d, "prep", "prep.md"), encoding="utf-8") as fh:
            return fh.read().split("To confirm", 1)[-1]


class Questions(unittest.TestCase):
    def ask(self, words):
        rows = [{"Company": f"Co {i}", "Industry": "Retail", "Employees": 50 + i, "Status": s} for i, s in enumerate(words)]
        return asked(customers=rows, prospects=[{k: r[k] for k in ("Company", "Industry", "Employees")} for r in rows])

    def test_an_unknown_customer_status_is_asked_about(self):
        text = self.ask(["Simmering", "Simmering", "active", "churned", "Sleeping"])
        self.assertIn("'Simmering' (2 customers)", text)
        self.assertIn("'Sleeping' (1 customers)", text)

    def test_usual_words_are_not(self):
        usual = ["Active", "Live", "churned", "Cancelled", "Current customer", "Former customer", "Inactive"]
        text = self.ask(usual)
        for s in usual:
            self.assertNotIn(f"'{s}' (", text)


if __name__ == "__main__":
    unittest.main()
