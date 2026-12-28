#!/usr/bin/env python3
"""The command line: exit codes and JSON errors, --prep, config "columns" and "names", spreadsheet-safe CSVs,
missing optional inputs, account-only activities and the as-of cut.
Run: python3 -m unittest test_cli.py (from this folder)."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "deal_journeys.py")
sys.path.insert(0, HERE)
import deal_journeys as m  # noqa: E402


def sh(*args):
    p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
    out = p.stdout.strip().splitlines()
    return p.returncode, (json.loads(out[-1]) if out else None), p.stderr


def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)
    return path


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


OPP_HEAD = ["Deal ID", "account_id", "Biz Line", "segment", "owner", "amount", "created_date", "close_date", "stage",
            "status"]
OPPS = [("X1", "ACME", "New business", "SMB", "R1", "1000", "2026-01-01", "2026-03-01", "Contract", "Booked"),
        ("X2", "BETA", "Expansion", "SMB", "R1", "2000", "2026-01-01", "2026-02-15", "Closed lost", "lost"),
        ("X3", "+Gamma", "New business", "SMB", "R2", "3000", "2026-02-01", "2026-12-30", "Proposal", "open"),
        ("X4", "＝SUM(A1)", "New business", "SMB", "R2", "-500", "2026-02-01", "2026-04-01", "Closed lost", "lost"),
        ("X5", "LATE", "New business", "SMB", "R2", "100", "2026-06-20", "2026-07-30", "Closed won", "won")]
HIST = [("X1", "Discovery", "2026-01-01"), ("X1", "Proposal", "2026-02-01"), ("X1", "Closed won", "2026-03-01"),
        ("X2", "Discovery", "2026-01-01"), ("X3", "Discovery", "2026-02-01"), ("X3", "Proposal", "2026-03-01"),
        ("X3", "Negotiation", "2026-06-20"),   # after the as-of date: set aside
        ("X4", "Discovery", "2026-02-01"), ("X5", "Discovery", "2026-06-20")]
ACTS = [("X1", "", "2026-01-05", "Email", "Outbound", "K1"), ("X1", "", "2026-03-20", "Email", "Outbound", "K1"),
        ("", "ACME", "2026-01-10", "Call", "Inbound", "K2"),     # account only: X1 is ACME's one open deal then
        ("", "NOBODY", "2026-01-10", "Call", "Inbound", "K3"),   # account with no deal: left out
        ("X3", "", "2026-02-02", "Webinar", "in", "K4"), ("X9", "", "2026-02-02", "Email", "out", "K5")]


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.d = self.tmp.name
        self.opps = write_csv(os.path.join(d, "opps.csv"), OPP_HEAD, OPPS)
        self.hist = write_csv(os.path.join(d, "hist.csv"), ["opportunity_id", "stage", "entered_date"], HIST)
        self.acts = write_csv(os.path.join(d, "acts.csv"), ["opportunity_id", "account_id", "date", "type",
                                                            "direction", "contact_id"], ACTS)
        self.cfg = self.config({"columns": {"Deal ID": "id", "Biz Line": "type"}, "stage_values": {"Booked": "won"},
                                "names": {"Won": "Booked"}, "closed_window": "all"})

    def tearDown(self):
        self.tmp.cleanup()

    def config(self, obj, name="cfg.json"):
        path = os.path.join(self.d, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(obj, fh)
        return path

    def full(self, *extra):
        return sh("--opportunities", self.opps, "--stage-history", self.hist, "--activities", self.acts,
                  "--config", self.cfg, "--as-of", "2026-06-01", "--out", os.path.join(self.d, "out"), *extra)

    def test_run_reads_your_columns_values_and_names(self):
        code, out, err = self.full()
        self.assertEqual(code, 0, err)
        eng = {r["opportunity_id"]: r for r in read_csv(os.path.join(self.d, "out", "deal_engagement.csv"))}
        self.assertEqual(eng["X1"]["outcome"], "won")          # "Booked" read as won through stage_values
        self.assertEqual(eng["X1"]["type"], "New business")    # "Biz Line" read as type through columns
        self.assertNotIn("X5", eng)                            # created after the as-of date
        self.assertEqual(eng["X3"]["current_stage"], "Proposal")   # the later move is set aside
        with open(os.path.join(self.d, "out", "report.md"), encoding="utf-8") as fh:
            report = fh.read()
        self.assertIn("| Proposal | Booked | end |", report)   # your word for Won in the report text
        trans = read_csv(os.path.join(self.d, "out", "transitions.csv"))
        self.assertIn("Won", {r["to_stage"] for r in trans})  # the CSV keeps the standard name

    def test_activities_attach_by_deal_or_by_the_one_open_deal_on_the_account(self):
        self.full()
        eng = {r["opportunity_id"]: r for r in read_csv(os.path.join(self.d, "out", "deal_engagement.csv"))}
        # X1: the Jan 5 email and the ACME account-only call; the email after the close is left out
        self.assertEqual((eng["X1"]["touchpoints"], eng["X1"]["communications"], eng["X1"]["contacts_touched"]),
                         ("2", "2", "2"))
        self.assertEqual(eng["X1"]["contacts_engaged"], "1")      # one of the two only got something from us
        self.assertEqual((eng["X3"]["touchpoints"], eng["X3"]["communications"]), ("1", "0"))   # a webinar is a touchpoint only
        with open(os.path.join(self.d, "out", "deal_journeys_summary.json"), encoding="utf-8") as fh:
            dropped = json.load(fh)["data_checks"]["dropped"]
        self.assertEqual(dropped["activity after the deal closed"], 1)
        self.assertEqual(dropped["account-only activity with no single open deal on that date"], 1)
        self.assertEqual(dropped["activity for an unknown deal"], 1)

    def test_csv_cells_that_look_like_formulas_are_neutralised_numbers_are_not(self):
        self.full()
        eng = {r["opportunity_id"]: r for r in read_csv(os.path.join(self.d, "out", "deal_engagement.csv"))}
        self.assertEqual(eng["X3"]["account"], "'+Gamma")
        self.assertEqual(eng["X4"]["account"], "'＝SUM(A1)")
        self.assertEqual(eng["X4"]["amount"], "-500")
        self.assertEqual(m.safe_cell("-12.5%"), "-12.5%")
        self.assertEqual(m.safe_cell("@cmd"), "'@cmd")

    def test_without_activities_or_history_sections_are_not_assessed(self):
        code, out, err = sh("--opportunities", self.opps, "--config", self.cfg, "--as-of", "2026-06-01",
                            "--out", os.path.join(self.d, "bare"))
        self.assertEqual(code, 0, err)
        with open(os.path.join(self.d, "bare", "report.md"), encoding="utf-8") as fh:
            report = fh.read()
        self.assertIn("no stage history file", report)
        self.assertIn("no activities file", report)
        eng = read_csv(os.path.join(self.d, "bare", "deal_engagement.csv"))
        self.assertEqual({r["communications"] for r in eng}, {""})   # blank, not zero

    def test_bad_input_exits_1_with_a_json_error(self):
        empty = write_csv(os.path.join(self.d, "empty.csv"), OPP_HEAD, [])
        nocol = write_csv(os.path.join(self.d, "nocol.csv"), ["id", "stage"], [("A", "Discovery")])
        cases = [(["--opportunities", os.path.join(self.d, "missing.csv")], "file not found"),
                 (["--opportunities", empty, "--config", self.cfg], "no rows"),
                 (["--opportunities", nocol], "no column for created"),
                 (["--opportunities", self.opps, "--as-of", "June"], "--as-of"),
                 (["--opportunities", self.opps, "--config", self.config({"early_window_days": 0}, "b1.json")],
                  "early_window_days"),
                 (["--opportunities", self.opps, "--config", self.config({"surprise": 1}, "b2.json")], "unknown key"),
                 (["--opportunities", self.opps, "--config", self.config({"columns": {"X": "nope"}}, "b3.json")],
                  "doesn't read")]
        for args, words in cases:
            with self.subTest(words=words):
                code, out, err = sh(*args, "--out", os.path.join(self.d, "x"))
                self.assertEqual(code, 1, err)
                self.assertFalse(out["ok"])
                self.assertIn(words, out["error"])
                self.assertNotIn("Traceback", err)

    def test_slash_dates_by_column_order(self):
        import datetime as dt
        self.assertEqual(m.parse_date("25/12/2026", "dmy"), dt.date(2026, 12, 25))
        self.assertEqual(m.parse_date("12/25/2026", "mdy"), dt.date(2026, 12, 25))
        self.assertEqual(m.parse_date("03/04/2026", None), dt.date(2026, 3, 4))   # can't tell: month first
        self.assertEqual(m.parse_date("03/04/2026", "dmy"), dt.date(2026, 4, 3))

    def test_default_as_of_is_the_latest_event_not_an_expected_close(self):
        code, out, err = sh("--opportunities", self.opps, "--stage-history", self.hist, "--activities", self.acts,
                            "--config", self.cfg, "--out", os.path.join(self.d, "noasof"))
        self.assertEqual(code, 0, err)
        self.assertEqual(out["as_of"], "2026-07-30")   # X5's close; X3's expected close (Dec 30) is not an event

    def test_no_deal_with_a_readable_created_date_is_bad_input(self):
        bad = write_csv(os.path.join(self.d, "bad.csv"), ["opportunity_id", "created_date", "stage"],
                        [("A", "soon", "Discovery"), ("B", "", "Discovery")])
        code, out, err = sh("--opportunities", bad, "--out", os.path.join(self.d, "x"))
        self.assertEqual(code, 1, err)
        self.assertIn("readable created date", out["error"])

    def test_prep_asks_for_a_required_column_it_cannot_find(self):
        # "Opened On" is an everyday name for created (revops_columns.py) and is read as it; a name nobody
        # could map is still asked about
        heads = ["opportunity_id", "Kickoff Mood", "stage", "status"]
        odd = write_csv(os.path.join(self.d, "odd.csv"), heads, [("A", "2026-01-01", "Discovery", "open")])
        code, out, err = sh("--prep", "--opportunities", odd, "--out", os.path.join(self.d, "prep2"))
        self.assertEqual(code, 0, err)
        with open(os.path.join(self.d, "prep2", "prep.md"), encoding="utf-8") as fh:
            self.assertIn("no column found for created", fh.read())

    def test_transition_shares_carry_their_denominator_and_interval(self):
        self.full()
        r = next(r for r in read_csv(os.path.join(self.d, "out", "transitions.csv"))
                 if r["from_stage"] == "Start" and r["to_stage"] == "Discovery")
        self.assertEqual((r["from_total"], r["share"], r["share_low"]), ("4", "1.0", "0.5101"))

    def test_usage_error_exits_2(self):
        code, _, err = sh("--out", os.path.join(self.d, "x"))
        self.assertEqual(code, 2)

    def test_prep_proposes_columns_order_and_asks_about_unknown_values(self):
        code, out, err = sh("--prep", "--opportunities", self.opps, "--stage-history", self.hist,
                            "--activities", self.acts, "--out", os.path.join(self.d, "prep"))
        self.assertEqual(code, 0, err)
        with open(os.path.join(self.d, "prep", "config.proposed.json"), encoding="utf-8") as fh:
            proposal = json.load(fh)
        self.assertEqual(proposal["stage_order"], ["Discovery", "Proposal", "Negotiation"])
        with open(os.path.join(self.d, "prep", "prep.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["files"]["opportunities"]["fields"]["id"], "deal_id")
        with open(os.path.join(self.d, "prep", "prep.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("'Booked'", text)          # a status prep can't read is asked about
        self.assertIn("Webinar (1)", text)       # an activity type that isn't a communication by default
        self.assertIn("No deal type column", text)   # "Biz Line" isn't a known name for the type
        self.assertFalse(os.path.exists(os.path.join(self.d, "prep", "report.md")))


SAMPLE = os.path.normpath(os.path.join(HERE, "..", "..", "..", "sample-data"))


@unittest.skipUnless(os.path.isfile(os.path.join(SAMPLE, "journey_touchpoints.csv")), "needs the pack's sample data")
class PackShapes(unittest.TestCase):
    def test_the_packs_existing_files_read_as_they_are(self):
        with tempfile.TemporaryDirectory() as d:
            code, out, err = sh("--opportunities", os.path.join(SAMPLE, "pipeline_opportunities.csv"),
                                "--stage-history", os.path.join(SAMPLE, "pipeline_stage_history.csv"),
                                "--activities", os.path.join(SAMPLE, "journey_touchpoints.csv"),
                                "--contact-roles", os.path.join(SAMPLE, "crm_contact_roles.csv"),
                                "--as-of", "2026-11-30", "--out", os.path.join(d, "o"))
            self.assertEqual(code, 0, err)
            with open(os.path.join(d, "o", "deal_journeys_summary.json"), encoding="utf-8") as fh:
                cols = json.load(fh)["data_checks"]["columns"]
        self.assertEqual(cols["activities"], {"account": "account_id", "contact": "person", "date": "timestamp",
                                              "direction": "direction", "type": "channel"})
        self.assertEqual(cols["contact_roles"], {"contact": "contact_id", "id": "opportunity_id", "role": "role"})


if __name__ == "__main__":
    unittest.main()
