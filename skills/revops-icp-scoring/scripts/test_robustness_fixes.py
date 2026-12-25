#!/usr/bin/env python3
"""Inputs the skill must refuse or handle without a traceback (found by tools/skill_robustness.py fuzz)."""
import os
import random
import sys
import tempfile
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icp_score as m  # noqa: E402


class RobustnessFixes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "reason_map.csv")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, data, encoding="utf-8"):
        with open(self.path, "wb") as fh:
            fh.write(data.encode(encoding))

    def test_reason_map_headers_in_any_case_or_spacing_are_read(self):
        self.write(" Pattern ,GROUP\r\nToo expensive,partial_fit\r\n,not_fit\r\n")
        self.assertEqual(m.load_reason_map(self.path), [("too expensive", "partial_fit")])

    def test_reason_map_saved_by_excel_as_windows_1252_is_read(self):
        self.write("pattern,group\nNo budget \u2013 2026,situational\n", "cp1252")
        self.assertEqual(m.load_reason_map(self.path), [("no budget \u2013 2026", "situational")])

    def test_reason_map_groups_are_read_in_any_case_and_a_blank_or_unknown_group_is_refused(self):
        self.write("pattern,group\nToo expensive,Partial Fit\nNo budget,NOT-FIT\n")
        self.assertEqual(m.load_reason_map(self.path), [("too expensive", "partial_fit"), ("no budget", "not_fit")])
        for bad in ("", "maybe"):
            self.write(f"pattern,group\nToo expensive,{bad}\n")
            with self.assertRaisesRegex(m.InputError, "a group is one of"):
                m.load_reason_map(self.path)

    def test_reason_map_without_the_columns_is_refused_with_a_message(self):
        self.write("reason,bucket\nToo expensive,partial_fit\n")
        with self.assertRaisesRegex(m.InputError, "pattern and a group column"):
            m.load_reason_map(self.path)

    def test_a_utf16_table_is_refused_with_a_message(self):
        self.write("account_id,industry\nA1,Software\n", "utf-16")
        with self.assertRaisesRegex(m.InputError, "UTF-16"):
            m.read_table(self.path)



class TwinIndexMatchesThePairwiseSearch(unittest.TestCase):
    """The grouped twin search must give exactly what comparing every prospect with every record gave."""

    def test_random_records(self):
        rng = random.Random(20261224)
        model = [{"attr": "industry", "iv": 0.31}, {"attr": "size_band", "iv": 0.2},
                 {"attr": "tech:bi-k", "iv": 0.17}, {"attr": "region", "iv": 0.2}]
        kinds = ["best", "active", "lost:not_fit", "churn:not_fit", "lost:situational"]

        def features():
            f = {"industry": rng.choice(["Retail", "Software", None]), "size_band": rng.choice(["1-50", "51-200", None]),
                 "region": rng.choice(["EU", "US"])}
            if rng.random() < 0.8:
                f["_tech"] = {t for t in ("bi-k", "crm-z") if rng.random() < 0.5}
            return f

        for _ in range(40):
            recs = [{"f": features(), "kind": rng.choice(kinds), "reason": rng.choice(["Price", "Timing", "", None]),
                     "rec": {"company": f"C{i}"}} for i in range(rng.randint(0, 60))]
            idx = m.TwinIndex(recs, model)
            for _ in range(10):
                f = features()
                fkey = idx.key(f)
                sims = idx.sims(fkey)
                for n in (1, 3, 5, 100):
                    want = sorted(recs, key=lambda r: -m.similarity(f, r["f"], model))[:n]
                    self.assertEqual([r["rec"]["company"] for r in idx.top(sims, n)],
                                     [r["rec"]["company"] for r in want])
                self.assertEqual(max(sims.values(), default=0.0),
                                 max((m.similarity(f, r["f"], model) for r in recs), default=0.0))
                present = [x for x in model if m.value_of(f, x["attr"]) is not None]
                for need in (1, 2, 3):
                    near = [r for r in recs if sum(1 for x in present
                                                   if m.value_of(f, x["attr"]) == m.value_of(r["f"], x["attr"])) >= need]
                    bad = [r for r in near if r["kind"].endswith(":not_fit")]
                    common = Counter(r.get("reason") or "unknown" for r in bad).most_common(1)[0][0] if bad else None
                    self.assertEqual(idx.near(fkey, need), (len(near), len(bad), common))


if __name__ == "__main__":
    unittest.main()
