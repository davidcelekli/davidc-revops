"""Blank share of the fields the ICP rests on (wiki failure mode icp-not-in-data) and one date order per file."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icp_score as m  # noqa: E402


def rows(*recs):
    return [m.normalise(r) for r in recs]


def cols(rs):
    return {c for r in rs for c in r if c != "_raw"}


class BlankFields(unittest.TestCase):
    CUST = rows({"domain": "a.example", "industry": "Retail", "employees": "120", "fleet": "40", "created_date": "2026-05-02"},
                {"domain": "b.example", "industry": "n/a", "employees": "", "fleet": "", "created_date": "2026-01-15"})
    PROS = rows({"domain": "", "industry": "Retail", "employees": "lots", "created_date": "2026-06-30"},
                {"domain": "d.example", "industry": "", "employees": "51-200", "created_date": "2026-07-01"})

    def got(self, **cfg):
        files = [("customers", self.CUST, cols(self.CUST)), ("prospects", self.PROS, cols(self.PROS))]
        return m.icp_fields(files, cfg)

    def test_shares_per_file_and_together(self):
        r = self.got(extra_attributes=["Fleet"])
        self.assertEqual(r["all"]["size"], {"accounts": 4, "blank": 1, "blank_share": 0.25, "unreadable": 1})
        self.assertEqual(r["all"]["industry"], {"accounts": 4, "blank": 2, "blank_share": 0.5})     # "n/a" is not an industry
        self.assertEqual(r["customers"]["industry"]["blank_share"], 0.5)
        self.assertEqual(r["all"]["website domain"]["blank"], 1)

    def test_a_file_without_the_column_is_not_counted_as_blank(self):
        r = self.got(extra_attributes=["Fleet"])
        self.assertEqual(r["all"]["domain measure: fleet"], {"accounts": 2, "blank": 1, "blank_share": 0.5})
        self.assertIn("not_assessed", r["prospects"]["domain measure: fleet"])

    def test_no_named_measure_is_not_assessed(self):
        self.assertIn("not_assessed", self.got()["all"]["domain measure"])

    def test_created_last_quarter(self):
        r = self.got()["created_last_quarter"]          # latest created date is 1 July, so last quarter is April to June
        self.assertEqual((r["from"], r["to"], r["industry"]["accounts"], r["industry"]["blank"]), ("2026-04-01", "2026-06-30", 2, 0))
        r = self.got(as_of="2026-04-10")["created_last_quarter"]
        self.assertEqual((r["from"], r["industry"]["blank_share"]), ("2026-01-01", 1.0))

    def test_no_created_date(self):
        r = m.icp_fields([("customers", rows({"industry": "Retail"}), {"industry"}), ("prospects", [], set())], {})
        self.assertIn("not_assessed", r["created_last_quarter"])
        self.assertIn("not_assessed", r["all"]["size"])


class DateOrder(unittest.TestCase):
    def read(self, *vals):
        rs = [{"won_date": v} for v in vals]
        m.settle_days(rs)
        return [r["won_date"] for r in rs]

    def test_the_file_decides_not_each_value(self):
        self.assertEqual(self.read("03/25/2026", "04/05/2026"), ["2026-03-25", "2026-04-05"])
        self.assertEqual(self.read("25/03/2026", "04/05/2026"), ["2026-03-25", "2026-05-04"])

    def test_an_impossible_date_does_not_vote(self):
        self.assertEqual(self.read("31/02/2026", "03/25/2026", "04/05/2026"), ["31/02/2026", "2026-03-25", "2026-04-05"])


class LongNumbersInBandLabels(unittest.TestCase):
    def test_band_cutoffs_are_written_in_full(self):
        """A cutoff of 1,234,568 was written 1.23457e+06."""
        rows = [{"_raw": {"cards": str(v)}} for v in (100, 250000, 1234567, 1234568, 1234569, 2500000, 7654321, 9000000)]
        m.setup_extra_attributes({"extra_attributes": ["cards"]}, rows)
        self.addCleanup(m.setup_extra_attributes, {}, [])
        labels = [m.extra_band("extra:cards", v) for v in ("100", "250000", "1234568", "9000000")]
        self.assertEqual(labels, ["under 250000", "250000 to under 1234568", "1234568 to under 2500000", "2500000 or more"])


if __name__ == "__main__":
    unittest.main()
