"""Coverage reads the extension layer's checks: text locators, company-level metrics, x- runs."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import coverage  # noqa: E402


class ClaimVerdict(unittest.TestCase):
    def test_string_regex_is_not_a_verdict(self):
        chk = {"skill": "claim-check", "expect": {"hit": False}, "locate": {"kind": "text", "regex": "TODO"}}
        self.assertIsNone(coverage.claim_verdict(chk))

    def test_row_regex_still_gives_the_verdict(self):
        chk = {"skill": "claim-check", "expect": {"hit": False}, "locate": {"kind": "csv_row", "regex": {"verdict": "^(?!FALSE$)"}}}
        self.assertEqual(coverage.claim_verdict(chk), "FALSE")


if __name__ == "__main__":
    unittest.main()
