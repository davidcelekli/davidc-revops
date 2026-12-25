"""Gaps found by tools/mutation_test.py: deliberate mistakes in renewals.py that no test noticed."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import renewals as m  # noqa: E402


class MutationGaps(unittest.TestCase):
    def test_a_renewal_due_today_is_not_past(self):
        # Changing `days < 0` to `days < 1` filed today's renewals as "Past renewal", and no test noticed.
        cfg = {"buckets": [30, 60, 90]}
        self.assertEqual(m.bucket_of(-1, cfg), "Past renewal")
        self.assertEqual(m.bucket_of(0, cfg), "T-30")
        self.assertEqual(m.bucket_of(30, cfg), "T-30")
        self.assertEqual(m.bucket_of(31, cfg), "T-60")
        self.assertEqual(m.bucket_of(91, cfg), "Later")


if __name__ == "__main__":
    unittest.main()
