"""Dates that read cleanly but stand in for a missing one are flagged, and real dates are not."""
import csv
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

import data_audit as m
from test_data_audit import flagged, opp, run


class PlaceholderDates(unittest.TestCase):
    def test_listed_and_out_of_range_dates_are_flagged(self):
        a = run([opp(1, close_date="9999-12-31"), opp(2, created_date="1900-01-01"),
                 opp(3, last_activity_date="1970-01-01"), opp(4, close_date="1899-06-30"), opp(5)])
        self.assertEqual(flagged(a, "placeholder_date"), ["O1", "O2", "O3", "O4"])
        detail = next(i["detail"] for i in a.issues if i["check"] == "placeholder_date" and i["record_id"] == "O1")
        self.assertIn("close_date is 9999-12-31", detail)

    def test_real_dates_near_the_edges_are_not_flagged(self):
        a = run([opp(1, created_date="1999-12-31"), opp(2, close_date="2030-01-15"), opp(3)])
        self.assertEqual(flagged(a, "placeholder_date"), [])

    def test_the_lists_are_configurable(self):
        cfg = m.load_config(None)
        cfg["placeholder_dates"] = ["2020-01-01"]
        cfg["placeholder_date_years"] = [1800, 10000]
        a = run([opp(1, created_date="2020-01-01"), opp(2, close_date="9999-12-31")], cfg)
        self.assertEqual(flagged(a, "placeholder_date"), ["O1"])


    def test_a_full_run_with_a_placeholder_writes_every_output(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "opps.csv")
            rows = [opp(1, close_date="9999-12-31"), opp(2)]
            with open(src, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            out = os.path.join(d, "out")
            with redirect_stdout(io.StringIO()):
                code = m.main(["--opportunities", src, "--as-of", "2026-11-30", "--out", out])
            self.assertEqual(code, 0)
            with open(os.path.join(out, "issues.csv"), encoding="utf-8") as fh:
                self.assertIn("placeholder_date", fh.read())
            with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
                self.assertIn("placeholder", fh.read().lower())


if __name__ == "__main__":
    unittest.main()
