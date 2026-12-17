#!/usr/bin/env python3
"""Day/month order per file: two thirds of the dates that can be read one way only decide, impossible dates ignored,
the odd ones listed. A file that can't tell takes the order the run's other files agree on, else month first, and says so.
Run: python3 -m unittest test_date_order.py (from this folder)."""

import csv
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import billing_collections as m  # noqa: E402

DAY = ["03/04/2026", "25/03/2026", "18/05/2026", "30/06/2026", "21/07/2026", "16/02/2026"]   # 03/04 = 3 April
MONTH = ["03/04/2026", "03/25/2026", "05/18/2026", "06/30/2026", "07/21/2026", "02/16/2026"]   # 03/04 = 4 March

MAIN = ("--invoices", ["invoice_id", "invoice_date", "amount", "status"], lambda i, v: [f"I{i}", v, "10", "open"])
SIDE = ("--finance", ["month", "revenue", "deferred_revenue"], lambda i, v: [v, "10", "5"])


def flat(x):
    return " ".join(str(v) for v in x) if isinstance(x, (list, tuple)) else str(x)


class DateOrder(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        m.DATE_ORDER.update({"set": "auto", "run": None, "from": ""})

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def csv(self, cols, rows):
        path = os.path.join(self.d, "f.csv")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(cols)
            w.writerows(rows)
        return path

    def read_payments(self, vs):
        out, _, info = m.load_payments(self.csv(["payment_id", "invoice_id", "payment_date", "amount"],
                                                [[f"P{i}", f"I{i}", v, "10"] for i, v in enumerate(vs)]), m.config())
        return out["I0"][0]["date"] if out["I0"] else None, flat(info["notes"])

    def read_deals(self, vs):
        out, _, info = m.load_deals(self.csv(["deal_id", "close_date"], [[f"D{i}", v] for i, v in enumerate(vs)]))
        return next((d["close"] for d in out if d["deal_id"] == "D0"), None), flat(info["notes"])

    def each(self, values, first, says=()):
        for name in [n for n in dir(self) if n.startswith("read_")]:
            with self.subTest(file=name[5:]):
                got, notes = getattr(self, name)(values)
                self.assertEqual(got, first)
                for word in says:
                    self.assertIn(word, notes)
                if not says:
                    self.assertNotIn("day-first", notes)

    def test_an_impossible_date_does_not_change_the_order(self):
        for bad in ("31/31/2026", "04/31/2026", "00/13/2026", "99/99/2026"):
            self.each(DAY + [bad], dt.date(2026, 4, 3))

    def test_one_stray_date_is_outvoted_and_named(self):
        self.each(DAY + ["03/25/2026"], dt.date(2026, 4, 3), ("read day-first", "1 can only be month-first"))
        self.each(MONTH + ["25/03/2026"], dt.date(2026, 3, 4), ("read month-first", "1 can only be day-first"))

    def test_two_thirds_decide_and_the_odd_ones_are_listed(self):
        self.each(DAY[:5] + MONTH[1:3], dt.date(2026, 4, 3), ("read day-first (4 dates", "2 can only be month-first", "05/18/2026"))
        self.each(MONTH[:5] + DAY[1:3], dt.date(2026, 3, 4), ("read month-first (4 dates", "2 can only be day-first"))

    def test_below_two_thirds_is_undecided_and_says_what_it_assumed(self):
        for vs, says in ((DAY + MONTH[1:], "both day-first (5) and month-first (5)"),
                         (DAY[:4] + MONTH[1:3], "both day-first (3) and month-first (2)")):
            self.each(vs, dt.date(2026, 3, 4), (says, "1 date(s) with two readings (03/04/2026) are read month first",
                                                "an assumption", "set date_order"))
            self.each(vs[1:] + vs[:1], dt.date(2026, 3, 25), (says,))       # one reading: kept, whatever is assumed

    def test_a_file_that_cannot_tell_takes_the_order_of_the_others(self):
        m.DATE_ORDER.update({"run": "dmy", "from": "day first in other.csv"})
        says = ("read day first, the order of the run's other dates (day first in other.csv)",)
        self.each(["03/04/2026", "05/06/2026"], dt.date(2026, 4, 3), says)
        self.each(DAY + MONTH[1:], dt.date(2026, 4, 3), says)
        self.each(MONTH, dt.date(2026, 3, 4))                             # near miss: its own dates tell

    def test_a_time_after_a_comma_and_a_word_do_no_harm(self):
        self.each([v + ", 10:15 AM" for v in DAY] + ["TBD"], dt.date(2026, 4, 3))
        self.each([v + " 10:15" for v in MONTH] + ["31/02/2026"], dt.date(2026, 3, 4))

    def test_one_typo_among_few_telling_dates_never_empties_the_file(self):
        self.each(MONTH[:4] + ["19/06/2026"], dt.date(2026, 3, 4), ("read month-first (3 dates", "19/06/2026"))
        self.each(DAY[:4] + ["06/19/2026"], dt.date(2026, 4, 3), ("read day-first (3 dates", "06/19/2026"))

    def test_as_many_one_way_as_the_other_cannot_be_decided(self):
        self.each(["03/04/2026", "07/08/2026", "19/06/2026", "06/19/2026"], dt.date(2026, 3, 4),
                  ("both day-first (1) and month-first (1)", "2 date(s) with two readings", "date_order"))

    def test_the_config_settles_the_order(self):
        self.addCleanup(m.DATE_ORDER.update, set="auto")
        m.DATE_ORDER["set"] = "dmy"
        self.each(["03/04/2026", "19/06/2026", "06/19/2026"], dt.date(2026, 4, 3), ("date_order is dmy", "06/19/2026"))
        self.each(MONTH, dt.date(2026, 4, 3), ("5 can only be month-first",))   # it wins over every date in the file
        m.DATE_ORDER["set"] = "mdy"
        self.each(["03/04/2026", "19/06/2026"], dt.date(2026, 3, 4), ("1 can only be day-first",))

    def test_config_values(self):
        for ok in ("auto", "dmy", "mdy"):
            self.assertIsNone(m.check_config(m.config({"date_order": ok})))
        for bad in ("ymd", "", None, ["dmy"], 1):
            self.assertIn("date_order", m.check_config(m.config({"date_order": bad})))

    def test_a_guess_is_stated(self):
        self.each(["03/04/2026", "05/06/2026"], dt.date(2026, 3, 4), ("2 date(s) with two readings (03/04/2026, 05/06/2026)", "month first", "set date_order"))
        self.each(["2026-04-03", "05/05/2026"], dt.date(2026, 4, 3))

    # whole runs: main file, the file that can't be read safely, and what the report must then say
    def run_files(self, files, config=None):
        import contextlib
        import io
        import json
        argv = []
        for opt, (cols, rows) in files.items():
            path = os.path.join(self.d, opt.strip("-") + ".csv")
            with open(path, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows([cols] + rows)
            argv += [opt, path]
        if config:
            with open(os.path.join(self.d, "c.json"), "w", encoding="utf-8") as fh:
                json.dump(config, fh)
            argv += ["--config", os.path.join(self.d, "c.json")]
        self.addCleanup(m.DATE_ORDER.update, set="auto")
        out, said = os.path.join(self.d, "out"), io.StringIO()
        shutil.rmtree(out, ignore_errors=True)
        with contextlib.redirect_stdout(said):
            code = m.main(argv + ["--as-of", "2026-12-01", "--out", out])
        report = ""
        if os.path.isdir(out):
            for name in (n for n in sorted(os.listdir(out)) if n.endswith(".md")):
                with open(os.path.join(out, name), encoding="utf-8") as fh:
                    text = fh.read()
                report = text if "data notes" in text.lower() else report
        return code, said.getvalue(), report

    TIE = ["03/04/2026", "07/08/2026", "09/10/2026", "19/06/2026", "06/19/2026"]
    RARE = ["19/06/2026"] * 20 + ["06/19/2026"] * 20 + ["03/04/2026"]      # mixed, 1 of 41 rows unread

    def test_an_undecided_main_file_stops_the_run(self):
        files = {MAIN[0]: (MAIN[1], [MAIN[2](i, v) for i, v in enumerate(self.TIE)])}
        code, said, _ = self.run_files(files)
        self.assertEqual(code, 1)
        self.assertIn("3 of 5 rows", said)
        self.assertIn("date_order", said)
        self.assertEqual(self.run_files(files, {"date_order": "dmy"})[0], 0)

    def test_an_undecided_optional_file_is_not_assessed(self):
        main = {MAIN[0]: (MAIN[1], [MAIN[2](i, "2026-06-19") for i in range(5)])}
        code, said, report = self.run_files({**main, SIDE[0]: (SIDE[1], [SIDE[2](i, v) for i, v in enumerate(self.TIE)])})
        self.assertEqual(code, 0, said)
        self.assertIn("can't be decided (set the date order in the settings)", report)
        notes = report[report.lower().index("## data notes"):]
        self.assertIn("3 of 5 rows have a date with two readings", next(x for x in notes.split("\n") if x.startswith("- ")))
        # near miss: one unread row in 41 is below 5%, so the file is used and the note still says so
        code, said, report = self.run_files({**main, SIDE[0]: (SIDE[1], [SIDE[2](i, v) for i, v in enumerate(self.RARE)])})
        self.assertEqual(code, 0, said)
        self.assertNotIn("is left out and what needs it", report)
        self.assertIn("1 date(s) with two readings (03/04/2026) are read month first", report)

    def test_one_file_settles_another(self):
        def both(main, side):
            return {MAIN[0]: (MAIN[1], [MAIN[2](i, v) for i, v in enumerate(main)]), SIDE[0]: (SIDE[1], [SIDE[2](i, v) for i, v in enumerate(side)])}
        quiet = ["03/04/2026", "07/08/2026", "09/10/2026"]
        for main, side, of in ((DAY, quiet, SIDE), (quiet, DAY, MAIN), (self.TIE, DAY, MAIN), (DAY, self.TIE, SIDE)):
            code, said, report = self.run_files(both(main, side))
            self.assertEqual(code, 0, said)
            self.assertEqual(m.DATE_ORDER["run"], "dmy")
            self.assertIn("are read day first, the order of the run's other dates (day first in ", report)
        # near miss: nothing tells in either file, so month first is assumed, at the top of the notes
        code, said, report = self.run_files(both(quiet, quiet))
        self.assertEqual(code, 0, said)
        notes = report[report.lower().index("## data notes"):]
        self.assertIn("set the date order to dmy", next(x for x in notes.split("\n") if x.startswith("- ")))

    def test_plain_files_stay_quiet(self):
        self.each(DAY, dt.date(2026, 4, 3))
        self.each(MONTH, dt.date(2026, 3, 4))
        self.each(["2026-04-03"] + MONTH[1:], dt.date(2026, 4, 3))

    def test_a_mixed_file_still_reads_what_has_one_reading(self):
        self.assertEqual(m.to_date("25/03/2026", None), dt.date(2026, 3, 25))
        self.assertEqual(m.to_date("03/25/2026", None), dt.date(2026, 3, 25))
        self.assertEqual(m.to_date("05/05/2026", None), dt.date(2026, 5, 5))
        self.assertIsNone(m.to_date("03/04/2026", None))

    def test_month_columns_follow_the_order_too(self):
        # month ends written day first: 04/03 is 4 March, so it belongs to March, not April
        vs = ["04/03/2026", "30/04/2026", "31/05/2026"]
        usage, _, _ = m.load_usage(self.csv(["account", "month", "quantity"], [["Oak", v, "5"] for v in vs]))
        self.assertEqual(usage["by"][(("account", "oak"), dt.date(2026, 3, 1))], 5)
        fin, _, _ = m.load_finance(self.csv(["month", "revenue"], [[v, "5"] for v in vs]))
        self.assertEqual(sorted(k[0].month for k in fin), [3, 4, 5])


if __name__ == "__main__":
    unittest.main()
