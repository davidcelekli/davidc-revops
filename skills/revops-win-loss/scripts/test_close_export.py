#!/usr/bin/env python3
"""An opportunity export from Close reads like the same deals written with plain columns: amounts in cents, lost
deals dated by `date_lost`, UTC timestamps, and `status_type` deciding the outcome whatever the status is called.
Columns and formats are Close's own (https://developer.close.com/openapi.json and its opportunity-export page)."""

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
import win_loss as skill  # noqa: E402

PLAIN = ["opportunity_id", "account_id", "account_name", "owner", "stage", "status", "amount", "currency",
         "created_date", "close_date"]
CLOSE = ["id", "lead_id", "lead_name", "user_name", "status_label", "status_type", "value", "value_currency",
         "value_formatted", "value_period", "date_created", "date_won", "date_lost"]
LABEL = {"won": "Signed", "lost": "Gone quiet", "open": "Proposal"}      # none of these says won or lost
STAMPS = {"original": "{} 15:53:52.829000+00:00", "iso8601": "{}T15:53:52+00:00", "excel": "{} 03:53:52 PM"}


def deals():
    for i in range(48):
        status = ("won", "lost", "lost", "open")[i % 4]
        close = "2026-12-20" if status == "open" else f"2026-0{3 + i % 6}-15"
        yield {"id": f"oppo_{9000 + i}", "lead": f"lead_{i}", "name": f"Lead {i}", "owner": f"Rep {i % 3}",
               "status": status, "amount": 5000 + 100 * i, "created": f"2026-0{1 + i % 6}-03", "close": close}


def plain_rows():
    return [[d["id"], d["lead"], d["name"], d["owner"], LABEL[d["status"]], d["status"], d["amount"], "USD",
             d["created"], d["close"]] for d in deals()]


def close_rows(stamp="original", stale=True, period="one_time"):
    t = STAMPS[stamp].format
    for d in deals():
        lost = d["status"] == "lost"
        yield [d["id"], d["lead"], d["name"], d["owner"], LABEL[d["status"]],
               "active" if d["status"] == "open" else d["status"], d["amount"] * 100, "USD", f"${d['amount']:,}", period,
               t(d["created"]), ("2027-02-01" if stale else "") if lost else d["close"], t(d["close"]) if lost else ""]


def without(column, rows):
    at = CLOSE.index(column)
    return [h for h in CLOSE if h != column], [r[:at] + r[at + 1:] for r in rows]


class CloseExport(unittest.TestCase):
    maxDiff = None

    def run_skill(self, head, rows, config=None):
        with tempfile.TemporaryDirectory() as tmp:
            path, out = os.path.join(tmp, "deals.csv"), os.path.join(tmp, "out")
            with open(path, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows([head] + list(rows))
            args = ["--opportunities", path, "--as-of", "2026-12-01", "--out", out]
            if config:
                with open(os.path.join(tmp, "config.json"), "w", encoding="utf-8") as fh:
                    json.dump(config, fh)
                args += ["--config", os.path.join(tmp, "config.json")]
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                code = skill.main(args)
            if code:
                return code, buf.getvalue(), ""
            with open(os.path.join(out, "win_loss_summary.json"), encoding="utf-8") as fh:
                summary = json.load(fh)
            with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
                return 0, summary, fh.read()

    def figures(self, *args, **kw):
        code, summary, report = self.run_skill(*args, **kw)
        self.assertEqual(code, 0, summary)
        # everything but the lists of column names and the reading notes, which describe the file itself
        return {k: v for k, v in summary.items() if k not in ("inputs", "notes")}, report

    def test_every_documented_format_gives_the_same_figures_as_plain_columns(self):
        plain, _ = self.figures(PLAIN, plain_rows())
        self.assertIn('"used_n": 36', json.dumps(plain))
        for stamp in STAMPS:
            for stale in (True, False):
                with self.subTest(stamp=stamp, stale_date_won=stale):
                    close, text = self.figures(CLOSE, close_rows(stamp, stale))
                    self.assertEqual(plain, close)
                    self.assertIn("divided by 100", text)

    def test_an_export_that_cannot_show_its_unit_is_refused_until_the_user_says(self):
        head, rows = without("value_formatted", close_rows())
        code, message, _ = self.run_skill(head, rows)
        self.assertNotEqual(code, 0)
        self.assertIn("value_formatted", message)
        self.assertNotIn("Traceback", message)
        code, summary, report = self.run_skill(head, rows, {"columns": {"value": "amount"}})
        self.assertEqual(code, 0, summary)
        self.assertNotIn("divided by 100", report)

    def test_a_trimmed_export_is_refused_or_read_the_same(self):
        plain, _ = self.figures([h for h in PLAIN if h != "stage"], [r[:4] + r[5:] for r in plain_rows()]) \
            if "win_loss" in skill.__name__ else (None, None)
        for column in ("status_type", "status_label"):
            with self.subTest(without=column):
                head, rows = without(column, close_rows())
                code, result, report = self.run_skill(head, rows)
                if code:
                    self.assertNotIn("Traceback", result)
                    continue
                self.assertEqual(column, "status_label")      # the outcome is still known, so the figures must match
                self.assertEqual(plain, self.figures(head, rows)[0])

    def test_mapping_the_columns_by_hand_does_not_bring_the_cents_back(self):
        plain, _ = self.figures(PLAIN, plain_rows())
        mapped, _ = self.figures(CLOSE, close_rows(), config={"columns": {"value": "amount", "date_won": "close_date"}})
        self.assertEqual(plain, mapped)

    def test_monthly_prices_are_said_to_be_monthly(self):
        _, text = self.figures(CLOSE, close_rows(period="monthly"))
        self.assertIn("48 of 48 deals are priced monthly", text)
        self.assertNotIn("priced monthly", self.figures(CLOSE, close_rows())[1])


class Reader(unittest.TestCase):
    """close_export.py itself; the other skills carry an identical copy."""

    def unit(self, *pairs):
        return skill.close_export.amount_unit([{"value": v, "value_formatted": f} for v, f in pairs])[0]

    def test_the_file_shows_its_own_unit(self):
        self.assertEqual(self.unit(("340000", "$3,400"), ("5000", "$50 monthly"), ("0", ""), ("", "")), "cents")
        self.assertEqual(self.unit(("123450", "1.234,50 \u20ac")), "cents")
        self.assertEqual(self.unit(("123456", "$1,234")), "cents")       # value_formatted without the cents
        self.assertEqual(self.unit(("3400", "$3,400")), "money")
        self.assertEqual(self.unit(("$3,400.00", "")), "money")
        self.assertIsNone(self.unit(("340000", "")))
        with self.assertRaises(skill.close_export.CloseExportError):
            self.unit(("340000", "$3,400"), ("3400", "$3,400"))

    def test_other_files_are_left_alone(self):
        rows = [{"value": "340000", "date_won": "2026-01-02 10:00:00", "status": "won"}]
        self.assertEqual(skill.close_export.convert(list(rows[0]), rows, {"amount": "value", "status": "status"}), (rows, []))

    def test_a_lost_deal_with_no_date_lost_keeps_date_won_and_says_so(self):
        head = ["status_label", "status_type", "date_won", "date_lost"]
        chosen = {"close_date": "date_won", "status": "status_type", "stage": "status_label"}
        rows = [dict(zip(head, ("Gone", "lost", "2026-02-01", ""))), dict(zip(head, ("Gone", "lost", "", "")))]
        out, notes = skill.close_export.convert(head, rows, chosen)
        self.assertEqual([r["date_won"] for r in out], ["2026-02-01", ""])
        self.assertEqual(len(notes), 1)
        self.assertIn("1 lost deals have no `date_lost`", notes[0])


if __name__ == "__main__":
    unittest.main()
