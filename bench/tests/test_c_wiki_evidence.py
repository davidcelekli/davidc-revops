import datetime as dt
import unittest

import c_helpers as h  # makes the bench modules importable in unittest discovery
import wiki_evidence


class WikiEvidenceTest(unittest.TestCase):
    def test_benchmark_table_with_escaped_separator(self):
        body = ("## Benchmarks\n| Cohort | Value | Date and sample | Source |\n"
                "|---|---|---|---|\n| A \\| B | 30% | 2024 | [^s] |\n"
                "## Pitfalls\n| A | 40% | 2025 | [^s] |\n")
        self.assertEqual([(cohort, date) for cohort, date, _ in wiki_evidence.benchmark_rows(body)],
                         [("A \\| B", "2024")])

    def test_live_queue_resolves_source_notes_and_buyer_fiscal_year(self):
        result = wiki_evidence.review(wiki_evidence.WIKI, dt.date(2026, 12, 11), 3)
        self.assertTrue(result["counts"]["review_vintage"])
        rows = [row for row in result["rows"] if row["metric"] == "metrics/commitment-burn-rate.md"]
        row = next(row for row in rows if row["vintage"] == 2027 and "fiscal" in row["date"])
        self.assertEqual((row["calendar_year_for_review"], row["status"]), (2026, "within_window"))
        self.assertTrue(any(source["evidence"] == "filing" and source["source_note"] for source in row["sources"]))


if __name__ == "__main__":
    unittest.main()
