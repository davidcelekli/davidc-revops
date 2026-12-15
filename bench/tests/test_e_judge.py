"""bench/judge.py: gradia's judge contract (verbatim quotes or abstain) and calibration pairs."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import judge  # noqa: E402

GRADIA = judge.DEFAULT_GRADIA


class NormaliseTest(unittest.TestCase):
    PACKET = {"criteria": [{"id": "a", "text": ""}, {"id": "b", "text": ""}, {"id": "c", "text": ""}]}

    def test_quotes_must_be_verbatim(self):
        v = {"criteria": [{"id": "a", "decision": "fail", "quote": "CAD 545,400", "reason": "r"},
                          {"id": "b", "decision": "pass", "quote": "not in it", "reason": "r"}]}
        n = judge.normalise(v, self.PACKET, "total CAD 545,400 booked")
        self.assertEqual(n["a"][0], "fail")
        self.assertEqual(n["b"][0], "abstain")
        self.assertEqual(n["c"][0], "abstain")

    def test_bad_decision_abstains(self):
        n = judge.normalise({"criteria": [{"id": "a", "decision": "maybe"}]}, self.PACKET, "")
        self.assertEqual(n["a"][0], "abstain")


@unittest.skipUnless(os.path.isfile(os.path.join(GRADIA, "gradia", "judges", "calibration.py")), "gradia-main absent")
class GradiaTest(unittest.TestCase):
    def test_prompt_is_gradias(self):
        self.assertIn("Quote a verbatim substring", judge.gradia_prompt(GRADIA))

    def test_calibration_counts_lenient_judges(self):
        with tempfile.TemporaryDirectory() as d:
            pk, vd = os.path.join(d, "p"), os.path.join(d, "v")
            os.makedirs(pk)
            os.makedirs(vd)
            ev = os.path.join(d, "report.md")
            with open(ev, "w") as fh:
                fh.write("Total $1,200 for a CAD company\n")
            packet = {"packet": "x__territories", "skill": "territories", "evidence": [os.path.relpath(ev, judge.REPO)],
                      "criteria": [{"id": "currency", "text": ""}, {"id": "labels", "text": ""}]}
            json.dump(packet, open(os.path.join(pk, "x__territories.json"), "w"))
            json.dump({"criteria": [{"id": "currency", "decision": "pass", "quote": "Total $1,200"},
                                    {"id": "labels", "decision": "pass", "quote": "for a CAD company"}]},
                      open(os.path.join(vd, "x__territories.json"), "w"))
            r = judge.calibrate(pk, vd, {"x__territories": {"currency": "fail", "labels": "pass"}}, GRADIA)
            self.assertEqual((r["pairs"], r["agreed"], r["lenient"]), (2, 1, 1))
            self.assertEqual(r["label_source"], "bench-author")
            r = judge.calibrate(pk, vd, {"x__territories": {"currency": "fail"}}, GRADIA,
                                "independent-practitioners")
            self.assertEqual(r["label_source"], "independent-practitioners")
            with self.assertRaisesRegex(ValueError, "unknown criterion or invalid label"):
                judge.calibrate(pk, vd, {"x__territories": {"currency": "maybe"}}, GRADIA)
            with self.assertRaisesRegex(ValueError, "unknown packets"):
                judge.calibrate(pk, vd, {"missing_packet": {"currency": "pass"}}, GRADIA)


if __name__ == "__main__":
    unittest.main()
