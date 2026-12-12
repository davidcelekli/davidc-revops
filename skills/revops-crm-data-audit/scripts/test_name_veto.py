#!/usr/bin/env python3
"""Near-identical account names that name different companies are not proposed as duplicates.
Run: python3 -m unittest test_name_veto.py (from this folder)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_audit as da  # noqa: E402
from test_data_audit import opp, rows, run  # noqa: E402

# Each pair scores 0.97 or more on Jaro-Winkler after normalising, the no-domain merge threshold.
DIFFERENT = [("Summit Partners East", "Summit Partners West"), ("Northwind Health 1", "Northwind Health 2"),
             ("Blue River Capital Fund I", "Blue River Capital Fund II"), ("Contoso Pharma UK", "Contoso Pharma US"),
             # the number glued on, and single letters, which are not stopwords
             ("Northwind Health1", "Northwind Health2"), ("Blue River Capital FundI", "Blue River Capital FundII"),
             ("Harbor Point Site12", "Harbor Point Site13"), ("Blue River Capital Fund A", "Blue River Capital Fund"),
             ("Blue River Capital Fund A", "Blue River Capital Fund B")]
SAME = [("Initech Software", "Initech Softwares"), ("Acme Labs", "Acme Lab"), ("Bank of Ireland", "Bank of Irland"),
        ("Brightpath Analytics", "Brightpath Analytcs"), ("Fabrikam Logistics Inc", "Fabrikam Logistic")]


def accounts(a, b):
    return rows("account", {"account_id": "A1", "account_name": a, "website": ""},
                {"account_id": "A2", "account_name": b, "website": ""})


class DistinguishingWords(unittest.TestCase):
    def test_the_pairs_really_are_near_identical_by_score(self):
        for a, b in DIFFERENT + SAME:
            na, nb = da.norm_name(a), da.norm_name(b)
            self.assertGreaterEqual(da.jaro_winkler(na, nb), da.DEFAULTS["name_similarity_no_domain"], (a, b))

    def test_a_marker_word_keeps_names_apart(self):
        for a, b in DIFFERENT:
            self.assertIsNotNone(da.distinguishing_words(da.name_tokens(a), da.name_tokens(b)), (a, b))

    def test_spelling_variants_are_not_distinguishing(self):
        for a, b in SAME:
            self.assertIsNone(da.distinguishing_words(da.name_tokens(a), da.name_tokens(b)), (a, b))

    def test_an_extra_word_is_distinguishing(self):
        self.assertEqual(da.distinguishing_words(["acme"], ["acme", "holdings"]), "'holdings' in one name only")


class MergeProposals(unittest.TestCase):
    def test_different_companies_are_not_merged_and_are_listed(self):
        # before: each pair became a duplicate group with the verdict "merge"
        for a, b in DIFFERENT:
            audit = run([opp(1)], account=accounts(a, b))
            self.assertEqual(audit.merges, [], (a, b))
            self.assertEqual(len(audit.names_kept_apart), 1, (a, b))
            self.assertTrue(any("not proposed as duplicates" in n for n in audit.notes), (a, b))

    def test_spelling_variants_still_merge(self):
        for a, b in SAME:
            audit = run([opp(1)], account=accounts(a, b))
            self.assertEqual(len(audit.merges), 1, (a, b))
            self.assertFalse(getattr(audit, "names_kept_apart", None), (a, b))


if __name__ == "__main__":
    unittest.main()
