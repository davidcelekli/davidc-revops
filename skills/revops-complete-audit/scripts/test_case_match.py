"""case_match.py: validating case profiles, reading "How it transfers", ranking cases for a company."""
import unittest

import case_match as cm

SEG = {"smb": "size", "mid-market": "size", "enterprise": "size", "early-stage": "size",
       "plg": "motion", "field-sales": "motion", "inside-sales": "motion",
       "usage-based": "model", "seat-subscription": "model",
       "software-platform": "offering", "physical-product": "offering"}


class ValidateProfile(unittest.TestCase):
    def test_a_good_profile_passes(self):
        p = {"size": "enterprise", "motion": ["field-sales", "inside-sales"], "industry": "banking",
             "ownership": "public", "era": "2016"}
        self.assertEqual(cm.validate_profile(p, SEG), [])

    def test_empty_profile_is_allowed(self):
        self.assertEqual(cm.validate_profile({}, SEG), [])

    def test_wrong_axis_unknown_slug_key_ownership_and_era_are_errors(self):
        errs = cm.validate_profile({"size": "plg", "model": "freemium", "colour": "red",
                                    "ownership": "family", "era": "the nineties"}, SEG)
        joined = " ".join(errs)
        for want in ("'plg' is a motion segment, not size", "'freemium' is not a segment slug",
                     "unknown key 'colour'", "ownership must be one of", "era must be a four-digit year"):
            self.assertIn(want, joined)

    def test_not_a_mapping(self):
        self.assertTrue(cm.validate_profile("enterprise", SEG))


TRANSFER = """
- **What carries over:** Put every request on the record.[^a]
- **What was specific to this case:** A listed company with 12,000 cases a quarter.[^b]
- **For a smaller or differently priced company:** Track the same SLA in a shared inbox.

[^a]: Source A.
"""


class ParseTransfer(unittest.TestCase):
    def test_three_labelled_bullets(self):
        out, errs = cm.parse_transfer(TRANSFER)
        self.assertEqual(errs, [])
        self.assertEqual(out["carries"], "Put every request on the record.[^a]")
        self.assertIn("12,000", out["specific"])
        self.assertTrue(out["adapt"].startswith("Track"))

    def test_missing_or_reordered_bullets_are_errors(self):
        lines = TRANSFER.strip().split("\n")
        _, errs = cm.parse_transfer("\n".join([lines[1], lines[0]]))
        self.assertTrue(any("exactly these bullets" in e for e in errs))
        _, errs = cm.parse_transfer("Some prose instead of bullets.")
        self.assertTrue(errs)

    def test_absent_section(self):
        self.assertEqual(cm.parse_transfer(None), (None, []))


CASES = [
    {"path": "/cases/a.md", "title": "A enterprise field", "scope": "failure mode",
     "profile": {"size": "enterprise", "motion": "field-sales", "model": "seat-subscription"},
     "transfer": {"carries": "Carry A.", "specific": "Specific A.", "adapt": "Adapt A."}},
    {"path": "/cases/b.md", "title": "B smb plg", "scope": "failure mode",
     "profile": {"size": "smb", "motion": "plg", "model": "usage-based"},
     "transfer": {"carries": "Carry B.", "specific": "Specific B.", "adapt": "Adapt B."}},
    {"path": "/cases/c.md", "title": "C unknown", "scope": "failure mode", "profile": {}, "transfer": {}},
]


class Rank(unittest.TestCase):
    def test_two_profiles_lead_with_different_cases(self):
        small = {"size": {"smb"}, "motion": {"plg"}, "model": {"usage-based"}}
        large = {"size": {"enterprise"}, "motion": {"field-sales"}, "model": {"seat-subscription"}}
        self.assertEqual(cm.split(small, CASES)[0][0]["path"], "/cases/b.md")
        self.assertEqual(cm.split(large, CASES)[0][0]["path"], "/cases/a.md")

    def test_unknown_axes_are_neutral_and_differences_count_against(self):
        mixed = {"size": {"smb"}, "model": {"seat-subscription"}}       # shares one axis with A, one with B
        ranked = cm.rank(mixed, CASES)
        self.assertEqual({c["path"]: c["score"] for c in ranked}, {"/cases/a.md": 0, "/cases/b.md": 0, "/cases/c.md": 0})
        self.assertEqual(ranked[0]["path"], "/cases/c.md")              # no known difference beats one
        self.assertEqual(cm.split(mixed, CASES)[0], [])                  # nothing scores above zero

    def test_a_single_motion_against_hybrid_motion_is_neutral(self):
        score, shared, differs = cm.compare({"motion": {"plg"}}, {"motion": "hybrid-motion"})
        self.assertEqual((score, shared, differs), (0, [], []))

    def test_hybrid_pricing_against_seats_or_usage_is_neutral(self):
        self.assertEqual(cm.compare({"model": {"hybrid-pricing"}}, {"model": "usage-based"})[0], 0)
        self.assertEqual(cm.compare({"model": {"hybrid-pricing"}}, {"model": "transactional"})[0], -3)

    def test_adaptation_line_only_for_a_smaller_or_differently_priced_company(self):
        bigger = cm.rank({"size": {"enterprise"}, "motion": {"plg"}}, CASES)
        b = next(c for c in bigger if c["path"] == "/cases/b.md")         # the case is smb, the company larger
        self.assertNotIn("Adapt B.", cm.differs_line(b))
        priced = next(c for c in cm.rank({"model": {"seat-subscription"}}, CASES) if c["path"] == "/cases/b.md")
        self.assertIn("For a smaller or differently priced company: Adapt B.", cm.differs_line(priced))

    def test_no_profile_keeps_the_wiki_order(self):
        closest, rest = cm.split({}, CASES)
        self.assertEqual(closest, [])
        self.assertEqual([c["path"] for c in rest], [c["path"] for c in CASES])

    def test_lines_say_why_and_what_differs(self):
        client = {"size": {"smb"}, "motion": {"field-sales"}}
        top = cm.split(client, CASES)[0]
        a = next(c for c in cm.rank(client, CASES) if c["path"] == "/cases/a.md")
        self.assertIn("motion (field-sales)", cm.why_line(a))
        self.assertIn("Carry A.", cm.why_line(a))
        d = cm.differs_line(a, {"smb": "Small business (SMB)"})
        self.assertIn("size: the case is enterprise, the company Small business (SMB)", d)
        self.assertIn("Specific A.", d)
        self.assertIn("Adapt A.", d)                                     # size differs, so the adaptation shows
        self.assertTrue(top)

    def test_client_from_segments_reads_aliases_and_rejects_wrong_axis(self):
        client, errs = cm.client_from_segments({"pricing_model": "usage-based", "motion": ["plg", "inside-sales"]}, SEG)
        self.assertEqual(errs, [])
        self.assertEqual(client, {"model": {"usage-based"}, "motion": {"plg", "inside-sales"}})
        _, errs = cm.client_from_segments({"size": "plg"}, SEG)
        self.assertTrue(errs)


class SegmentLines(unittest.TestCase):
    def test_bullets_and_table_rows_that_link_segments(self):
        sec = """
- [Usage-based](../segments/usage-based.md) and [PLG](../segments/plg.md): crediting is the problem.[^a]
- A line with no segment link.

| Segment | What changes | Warning sign |
|---|---|---|
| [SMB](../segments/smb.md) | High volume | Discounts below self-serve |
"""
        items = cm.segment_items(sec)
        self.assertEqual([i[0] for i in items], [["plg", "usage-based"], ["smb"]])
        self.assertIn("What changes: High volume; Warning sign: Discounts below self-serve", items[1][1])

    def test_prose_sentences_name_segments_in_words(self):
        sec = "The rule is the same. Enterprise deals add legal fields.[^g] Short transactional sales run one gate.[^c]"
        got = cm.prose_items(sec)
        self.assertEqual([g[0] for g in got], [["enterprise"], ["transactional"]])
        self.assertTrue(got[0][1].endswith("[^g]"))

    def test_for_profile_keeps_only_the_companys_segments(self):
        items = [(["enterprise"], "big"), {"segments": ["smb", "plg"], "text": "small"}]
        self.assertEqual(cm.for_profile({"size": {"smb"}}, items), [{"segments": ["smb"], "text": "small"}])
        self.assertEqual(cm.for_profile({}, items), [])


if __name__ == "__main__":
    unittest.main()
