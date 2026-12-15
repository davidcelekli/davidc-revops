#!/usr/bin/env python3
"""A HubSpot export with internal names (hs_object_id, dealstage = closedwon) reads like one with labels."""

import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_journeys as skill  # noqa: E402

LABELS = ["opportunity_id", "stage", "amount", "created_date", "close_date", "owner", "type", "loss_reason"]
INTERNAL = ["hs_object_id", "dealstage", "amount", "createdate", "closedate", "hubspot_owner_id", "dealtype",
            "closed_lost_reason"]
STAGES = {"Closed Won": "closedwon", "Closed Lost": "closedlost", "Proposal": "Proposal"}


def deals():
    for i in range(48):
        stage = ("Closed Won", "Closed Lost", "Closed Lost", "Proposal")[i % 4]
        yield [str(9000 + i), stage, str(5000 + 100 * i), f"2026-0{1 + i % 6}-03", f"2026-0{3 + i % 6}-15",
               f"Rep {i % 3}", "New business", "Price" if stage == "Closed Lost" else ""]


class HubSpotExport(unittest.TestCase):
    def summary(self, head, stage_name):
        with tempfile.TemporaryDirectory() as tmp:
            path, out = os.path.join(tmp, "deals.csv"), os.path.join(tmp, "out")
            with open(path, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows([head] + [[r[0], stage_name(r[1])] + r[2:] for r in deals()])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = skill.main(["--opportunities", path, "--as-of", "2026-12-01", "--out", out])
            self.assertEqual(code, 0, buf.getvalue())
            with open(os.path.join(out, "deal_journeys_summary.json"), encoding="utf-8") as fh:
                return json.load(fh)

    def test_internal_names_give_the_same_results_as_labels(self):
        labels = self.summary(LABELS, str)
        internal = self.summary(INTERNAL, STAGES.get)
        for key in ('deals',):
            self.assertEqual(labels[key], internal[key], key)
        self.assertEqual(internal["deals"]["open"], 12)     # only the proposals; closed deals are closed


if __name__ == "__main__":
    unittest.main()
