import unittest

import c_helpers as h  # makes the bench modules importable in unittest discovery
import calibration


class CalibrationTest(unittest.TestCase):
    def test_forecast_counts_misses_and_penalizes_width(self):
        rows = [{"quarter": f"Q{i}", "checkpoint": "day 14", "actual": actual, "p10": 80, "p90": 120}
                for i, actual in enumerate((100, 70, 130, None))]
        result = calibration.forecast_summary(rows)
        self.assertEqual((result["scored"], result["inside"], result["below"], result["above"], result["missing"]),
                         (3, 1, 1, 1, 1))
        self.assertEqual(result["mean_width"], 40)
        self.assertAlmostEqual(result["mean_interval_score"], (40 + 140 + 140) / 3)
        with self.assertRaisesRegex(ValueError, "duplicate forecast snapshot"):
            calibration.forecast_summary(rows + rows[:1])

    def test_bands_keep_unscored_outcomes_visible(self):
        result = calibration.health_summary([
            {"case_id": "r1", "band": "red", "churned": "1", "probability": "0.9"},
            {"case_id": "r2", "band": "green", "churned": "0", "probability": "0.1"},
            {"case_id": "r3", "band": "", "churned": "1"},
            {"case_id": "r4", "band": "red", "churned": ""},
        ])
        self.assertEqual((result["mature_outcomes"], result["missing_outcomes"], result["unscored_churns"]), (3, 1, 1))
        self.assertAlmostEqual(result["bands"]["red"]["lift"], 1.5)
        self.assertAlmostEqual(result["mean_brier_score"], 0.01)
        result = calibration.health_summary([{"case_id": "r1", "band": "red", "churned": "0"}])
        self.assertIsNone(result["mean_brier_score"])
        self.assertEqual(result["probability_bins"], [])


if __name__ == "__main__":
    unittest.main()
