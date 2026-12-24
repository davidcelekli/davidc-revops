"""The audit report cites the worked cases closest to the company's profile, on the shipped kit.

The same answers under two different profiles must lead with different cases, each with why it
applies and what differs, and keep every other case as further reading.
"""
import json
import os
import unittest

import run_audit as ra

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = ra.Kit(json.load(open(os.path.join(HERE, "..", "references", "audit-kit.json"), encoding="utf-8")))
FAILURE = "comp-pays-wrong-behaviour"
ANSWERS = {"answers": {"PLN-Q07": {"answer": "Reps are paid on bookings, whatever the account goes on to use.",
                                   "heard": [FAILURE]}}}
SMALL_USAGE = {"segments": {"size": "smb", "pricing_model": "usage-based", "motion": "plg"}}
LARGE_SEATS = {"segments": {"size": "enterprise", "pricing_model": "seat-subscription", "motion": "field-sales"}}


def finding(profile):
    segs, axes, prof = ra.read_profile(KIT, profile)
    a, m = ra.read_answers(KIT, ANSWERS)
    report = ra.build_report(KIT, segs, axes, prof, a, m, "2026-12-23")
    return next(f for f in report["findings"] if f["path"].endswith("/%s.md" % FAILURE))


class CasesFollowTheProfile(unittest.TestCase):
    def test_two_profiles_lead_with_different_cases(self):
        small, large = finding(SMALL_USAGE), finding(LARGE_SEATS)
        lead_small = [c for c in small["cases"] if c["closest"]]
        lead_large = [c for c in large["cases"] if c["closest"]]
        self.assertTrue(lead_small and lead_large)
        self.assertNotEqual(lead_small[0]["path"], lead_large[0]["path"])
        self.assertIn("snowflake", lead_small[0]["path"])                 # usage-priced, product-led
        self.assertIn("Enterprise", lead_large[0]["case_profile"])         # a large company's case, not a usage-led one
        self.assertNotIn("snowflake", " ".join(c["path"] for c in lead_large))

    def test_the_lead_says_why_it_applies_and_what_differs(self):
        lead = finding(SMALL_USAGE)["cases"][0]
        self.assertTrue(lead["closest"])
        self.assertIn("pricing model (Usage-based)", lead["why"])
        self.assertIn("size: the case is Enterprise", lead["differs"])
        self.assertIn("smaller", lead["differs"])                         # size differs, so the adaptation line shows

    def test_every_case_is_kept_and_listed_once(self):
        small, large = finding(SMALL_USAGE), finding(LARGE_SEATS)
        self.assertEqual(sorted(c["path"] for c in small["cases"]), sorted(c["path"] for c in large["cases"]))
        self.assertEqual(len({c["path"] for c in small["cases"]}), len(small["cases"]))
        self.assertLessEqual(len([c for c in small["cases"] if c["closest"]]), 2)

    def test_the_markdown_shows_closest_then_further_reading(self):
        segs, axes, prof = ra.read_profile(KIT, SMALL_USAGE)
        a, m = ra.read_answers(KIT, ANSWERS)
        md = ra.render_report_md(ra.build_report(KIT, segs, axes, prof, a, m, "2026-12-23"))
        self.assertIn("- Closest case for this company: Public case: Snowflake", md)
        self.assertIn("- Further reading: ", md)

    def test_no_shared_axis_means_nothing_is_called_closest(self):
        f = finding({"segments": {"offering": "professional-services"}})
        self.assertFalse(any(c["closest"] for c in f["cases"]))


    def test_findings_carry_what_the_wiki_says_for_these_segments(self):
        small, large = finding(SMALL_USAGE), finding(LARGE_SEATS)
        self.assertTrue(small["for_this_profile"] and large["for_this_profile"])
        self.assertLessEqual(len(small["for_this_profile"]), ra.MAX_FOR_PROFILE)
        self.assertTrue(all(set(x["segments"]) <= {"smb", "usage-based", "plg"} for x in small["for_this_profile"]))
        self.assertNotEqual([x["text"] for x in small["for_this_profile"]], [x["text"] for x in large["for_this_profile"]])


if __name__ == "__main__":
    unittest.main()
