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
        r = subprocess.run([sys.executable, os.path.join(HERE, "deal_check.py"), "--prep", *args, "--out", os.path.join(d, "prep")],
                           capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stdout + r.stderr)
        with open(os.path.join(d, "prep", "prep.md"), encoding="utf-8") as fh:
            return fh.read().split("To confirm", 1)[-1]


class Questions(unittest.TestCase):
    def ask(self, words):
        return asked(deals=[{"Deal ID": f"D{i}", "Status": s, "Product": "Seat", "Quantity": 1, "List Price": 10, "Net Price": 9}
                            for i, s in enumerate(words)], price_book=[{"Product": "Seat", "List Price": 10}])

    def test_an_unknown_status_is_asked_about_with_its_count(self):
        text = self.ask(["Simmering", "Simmering", "Closed Won", "Proposal"])
        self.assertIn("'Simmering' (2 lines)", text)
        self.assertIn("won or lost", text)

    def test_usual_words_are_not(self):
        usual = ["Closed Won", "Closed Lost", "Negotiation", "Open", "Proposal sent"]
        text = self.ask(usual)
        for s in usual:
            self.assertNotIn(f"'{s}' (", text)


if __name__ == "__main__":
    unittest.main()
