#!/usr/bin/env python3
"""One health matrix per customer segment: assignment, inheritance, calibration and fallback per segment, signals that
behave differently, ranking, and no change at all without a segments block."""

import csv
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import renewals as rn  # noqa: E402
from test_health_matrix import Book as _Book, run, write_csv  # noqa: E402

A = [f"Ash {i:02d}" for i in range(40)]      # small customers: 0-11 churn after their logins fall
B = [f"Birch {i:02d}" for i in range(40)]    # large customers: 0-11 churn after their logins rise
GONE = set(A[:12] + B[:12])
BLOCKS = {"small": {"labels": ["SMB"], "weights": "recommended"}, "large": {"labels": ["Commercial"]}}


class Seg(_Book):
    def data(self, labels=None, wide=None, values=None, people=None, contacts=None, header="segment"):
        """The shared book plus a segment column on the contracts; labels(account) gives the label."""
        people = people or A + B
        score = wide or (lambda a, d: [("50" if (a in GONE) == (a in A) else "100"), "100", "45", "50", "0", "9", "0"])
        args = self.book([a for a in people if a in GONE], [a for a in people if a not in GONE], wide=score,
                         values=values, contacts=contacts)
        path = args[args.index("--contracts") + 1]
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        label = labels or (lambda a: "SMB" if a in A else "Commercial")
        write_csv(path, rows[0] + [header], [r + [label(r[0])] for r in rows[1:]])
        return args

    def prof(self, blocks=BLOCKS, **top):
        with open(self.p("profile.json"), "w", encoding="utf-8") as fh:
            json.dump({"pricing": "seat", **top, **({"segments": blocks} if blocks is not None else {})}, fh)
        return ["--profile", self.p("profile.json")]

    def out(self, args, name="out"):
        code, msg = run(*args, "--as-of", "2026-12-01", "--out", self.p(name))
        self.assertEqual(code, 0, msg)
        with open(os.path.join(self.p(name), "health_matrix.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def table(self, file, name="out"):
        with open(os.path.join(self.p(name), file), newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))


class Unchanged(Seg):
    def test_without_a_block_a_segment_column_changes_nothing_but_the_unmatched_header_list(self):
        args = self.data() + self.prof(None)
        self.out(args, "with")
        path = args[args.index("--contracts") + 1]
        with open(path, newline="", encoding="utf-8") as fh:
            rows = [r[:-1] for r in csv.reader(fh)]
        write_csv(path, rows[0], rows[1:])
        self.out(args, "without")
        self.assertEqual(sorted(os.listdir(self.p("with"))), sorted(os.listdir(self.p("without"))))
        self.assertNotIn("health_accounts.csv", os.listdir(self.p("with")))
        for f in os.listdir(self.p("with")):
            with self.subTest(f=f):
                a, b = (open(os.path.join(self.p(d), f), encoding="utf-8").read() for d in ("with", "without"))
                if f == "renewals_summary.json":
                    a, b = json.loads(a), json.loads(b)
                    self.assertEqual(a["inputs"]["contracts"].pop("not_matched"), ["segment"])
                    b["inputs"]["contracts"].pop("not_matched")
                if f != "report.md":      # the report lists headers it didn't read
                    self.assertEqual(a, b)

    def test_the_company_wide_matrix_is_the_same_with_segments_beside_it(self):
        args = self.data()
        alone = self.out(args + self.prof(None), "a")
        both = self.out(args + self.prof(), "b")
        self.assertIn("segments", both)
        both.pop("segments")
        self.assertEqual(alone, both)


class ProfileChecks(Seg):
    def test_mistakes_are_refused_by_name(self):
        args = self.data()
        for blocks, word in (({"small": {"colour": 1}}, "colour"), ({"small": {"expansion_owner": "AM"}}, "expansion_owner"),
                             ({"small": {"motion": "plug"}}, "segments.small: motion"), ({"small": 3}, "segments"),
                             ({"small": {"bands": {"amber": 4}}}, "bands"), ({"small": {"bands": {"red": 90}}}, "red"),
                             ({"small": {"labels": ["X"]}, "large": {"labels": ["x"]}}, "already used"),
                             ({"small": {"signals": {"nps": {"weight": -1}}}}, "segments.small: signals.nps.weight"),
                             (["small"], "segments")):
            with self.subTest(word=word):
                code, msg = run(*args, *self.prof(blocks), "--as-of", "2026-12-01", "--out", self.p("bad"))
                self.assertEqual(code, 1)
                self.assertIn(word, msg["error"])

    def test_the_template_with_segments_loads(self):
        p = rn.load_profile(os.path.join(os.path.dirname(rn.__file__), "..", "templates", "profile_segments.json"))
        self.assertEqual(sorted(p["segments"]), ["enterprise", "small business"])

    def test_a_block_overrides_only_what_it_names(self):
        doc = self.out(self.data() + self.prof(
            {"small": {"labels": ["SMB"], "signals": {"nps": {"weight": 3}}, "bands": {"green": 90}}, "commercial": {}},
            motion="plg", signals={"nps": {"weight": 7, "label": "Survey"}, "support": {"weight": 1}}))
        m = doc["segments"]["matrices"]
        w = {n: {x["signal"]: x for x in m[n]["inputs"]} for n in m}
        self.assertEqual((w["small"]["nps"]["weight"], w["small"]["nps"]["label"], w["small"]["support"]["weight"]),
                         (3, "Survey", 1))
        self.assertEqual(w["commercial"]["nps"]["weight"], 7)
        self.assertEqual(m["small"]["profile"]["motion"]["value"], "plg")
        self.assertEqual((m["small"]["definition"]["bands"]["Green"], m["commercial"]["definition"]["bands"]["Green"]),
                         ("90-100", "80-100"))


class Assignment(Seg):
    def test_blank_unmapped_and_conflicting_accounts_use_the_company_wide_matrix_and_are_listed(self):
        tag = {A[20]: "", A[21]: "Charity", A[22]: "Commercial"}
        args = self.data(labels=lambda a: tag.get(a, "smb " if a in A else "COMMERCIAL"), header="Customer Segment",
                         contacts=None)
        path = self.p("people.csv")
        write_csv(path, ["account", "contact", "role", "last_activity", "left", "segment"],
                  [[A[22], "Kim", "Champion", "2026-11-25", "", "SMB"], [A[23], "Lee", "Champion", "2026-11-25", "", "SMB"]])
        sg = self.out(args + ["--contacts", path] + self.prof())["segments"]
        self.assertEqual({x["account"]: x["reason"] for x in sg["company_wide_accounts"]},
                         {A[20]: "no segment", A[21]: "segment not in the profile", A[22]: "conflicting segments"})
        self.assertEqual(sg["unmapped_labels"], {"Charity": 1})
        self.assertEqual([x["account"] for x in sg["conflicts"]], [A[22]])
        rows = {r["account"]: r for r in self.table("health_accounts.csv")}
        self.assertEqual(len(rows), 80)
        for a in tag:
            self.assertEqual((rows[a]["matrix_used"], rows[a]["score"]), ("company-wide", rows[a]["company_wide_score"]))
        self.assertEqual((rows[A[23]]["matrix_used"], rows[B[23]]["matrix_used"]), ("small", "large"))

    def test_a_customer_that_moved_segment_is_not_a_conflict(self):
        args = self.data(labels=lambda a: "" if a == A[30] else "SMB" if a in A else "Commercial")
        path = args[args.index("--signals") + 1]
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        write_csv(path, rows[0] + ["segment"], [r + [("SMB" if r[1] < "2026-07" else "Commercial") if r[0] == A[30] else ""]
                                                for r in rows[1:]])
        sg = self.out(args + self.prof())["segments"]
        self.assertEqual(sg["conflicts"], [])
        self.assertEqual({r["account"]: r["segment"] for r in self.table("health_accounts.csv")}[A[30]], "large")

    def test_no_segment_column_is_said_and_size_is_never_used(self):
        sg = self.out(self.data(header="plan_size") + self.prof())["segments"]
        self.assertEqual((sg["columns_read"], sg["company_wide_by_reason"]), ({}, {"no segment": 80}))
        with open(os.path.join(self.p("out"), "health_matrix.md"), encoding="utf-8") as fh:
            self.assertIn("no segment column was found", fh.read())


class BlankAccounts(Seg):
    def test_signal_rows_with_no_account_do_not_stop_the_run_or_get_a_row(self):
        args = self.data()
        with open(args[args.index("--signals") + 1], "a", encoding="utf-8") as fh:
            fh.write(",2026-11-30,10,100,1,50,9,1,90\n")
        self.out(args + self.prof())
        self.assertEqual(len(self.table("health_accounts.csv")), 80)
        self.out(args + self.prof(None), "b")      # the same without segments


class PerSegment(Seg):
    def test_each_segment_is_calibrated_on_its_own_history(self):
        doc = self.out(self.data() + self.prof())
        m = doc["segments"]["matrices"]
        row = {n: next(r for r in m[n]["calibration"]["rows"] if r["signal"] == "usage") for n in m}
        self.assertEqual([(row[n]["accounts"], row[n]["events"], row[n]["auc"]) for n in ("small", "large")],
                         [(40, 12, 1.0), (40, 12, 0.0)])
        self.assertEqual((m["small"]["weights_used"], m["large"]["weights_used"]), ("recommended", "start"))
        self.assertEqual(m["small"]["calibration"]["recommended_weights"]["usage"], 100)
        self.assertNotIn("fallback", m["small"]["calibration"])
        # pooled, the two cancel out: the company-wide row can't see either
        self.assertEqual(next(r for r in doc["calibration"]["rows"] if r["signal"] == "usage")["auc"], 0.5)
        d = [x for x in doc["segments"]["differences"] if x["signal"] == "usage"]
        self.assertEqual([(x["kind"], x["predicts_in"], x["other"]) for x in d], [("opposite directions", "small", "large")])

    def test_percentiles_are_ranked_inside_the_segment(self):
        def wide(a, d):
            return ["100", "100", "45", "50", str(A.index(a) if a in A else 100 + B.index(a)), "9", "0"]
        blocks = {"small": {"labels": ["SMB"], "signals": {"support_by_tier": {"weight": 10}}}, "large": {"labels": ["Commercial"]}}
        self.out(self.data(wide=wide, values={a: "1000" for a in A + B}) + self.prof(blocks))
        doc = self.out(self.data(wide=wide, values={a: "1000" for a in A + B}) + self.prof(
            {k: dict(v, signals={"support_by_tier": {"weight": 10}}) for k, v in blocks.items()}))
        best = {n: max(x["signals"]["support_by_tier"] for x in d["accounts"]) for n, d in doc["segments"]["matrices"].items()}
        self.assertEqual(best, {"small": 100.0, "large": 100.0})

    def test_small_history_falls_back_labelled_and_no_difference_is_claimed(self):
        few = A + B[:3] + B[12:20]
        doc = self.out(self.data(people=few) + self.prof(
            {"small": {"labels": ["SMB"]}, "large": {"labels": ["Commercial"], "weights": "recommended"}}))
        cal = doc["segments"]["matrices"]["large"]["calibration"]
        self.assertTrue(cal["small_sample"])
        self.assertIsNone(cal["recommended_weights"])
        self.assertEqual(cal["fallback"]["source"], "company-wide calibration")
        self.assertEqual(cal["fallback"]["score"], doc["calibration"]["score"])
        self.assertEqual(doc["segments"]["matrices"]["large"]["weights_used"], "recommended, company-wide")
        self.assertEqual(doc["segments"]["differences"], [])

    def test_nothing_is_borrowed_when_the_company_is_small_too_or_start_weights_were_asked_for(self):
        doc = self.out(self.data(people=A[:3] + B[:3] + A[12:20] + B[12:20]) + self.prof())
        for d in doc["segments"]["matrices"].values():
            self.assertEqual((d["weights_used"], d["calibration"]["fallback"]["weights_applied"]), ("start", False))
            self.assertIn("company-wide history too small", d["calibration"]["fallback"]["source"])
        few = self.out(self.data(people=A + B[:3] + B[12:20]) + self.prof({"large": {"labels": ["Commercial"]}}), "b")
        self.assertEqual(few["segments"]["matrices"]["large"]["weights_used"], "start")

    def test_the_same_behaviour_in_both_segments_stays_quiet(self):
        same = lambda a, d: ["50" if a in GONE else "100", "100", "45", "50", "0", "9", "0"]  # noqa: E731
        self.assertEqual(self.out(self.data(wide=same) + self.prof())["segments"]["differences"], [])

    def test_a_segment_nobody_carries_is_said(self):
        doc = self.out(self.data() + self.prof({**BLOCKS, "public sector": {}}))
        self.assertEqual(doc["segments"]["matrices"]["public sector"]["accounts_in_segment"], 0)
        with open(os.path.join(self.p("out"), "health_matrix.md"), encoding="utf-8") as fh:
            self.assertIn("no account carries the segment public sector", fh.read())


class Ranking(Seg):
    def test_at_risk_is_ranked_by_band_then_value_not_score(self):
        low = {A[12]: ["10", "100"], A[13]: ["50", "100"], B[13]: ["40", "100"], B[12]: ["75", "100"]}
        wide = lambda a, d: low.get(a, ["100", "100"]) + ["50", "50", "0", "9", "0"]  # noqa: E731
        blocks = {"small": {"labels": ["SMB"], "signals": {"seat_utilisation": {"weight": 0}, "support": {"weight": 0},
                                                         "nps": {"weight": 0}, "late_payment": {"weight": 0}}}}
        blocks["large"] = {"labels": ["Commercial"], "signals": blocks["small"]["signals"], "bands": {"red": 45}}
        self.out(self.data(wide=wide, values={A[12]: "500", A[13]: "900", B[13]: "700", B[12]: "90000"}) +
                 self.prof(blocks))
        rows = self.table("at_risk.csv")
        self.assertEqual([(r["account"], r["health_score"], r["band"], r["risk_rank"]) for r in rows],
                         [(A[13], "50.0", "Red", "1"), (B[13], "40.0", "Red", "2"), (A[12], "10.0", "Red", "3")])
        self.assertEqual([r["matrix_used"] for r in rows], ["small", "large", "small"])

    def test_currencies_are_never_compared(self):
        rows = [{"account": a, "tier": "action", "band": "Red", "currency": c, "annual_value": v}
                for a, c, v in (("x", "USD", 5.0), ("y", "JPY", 900.0), ("z", "USD", 9.0), ("w", "", "1.0 EUR; 2.0 USD"))]
        rn.rank_by_band(rows, {})
        self.assertEqual([r["account"] for r in rows], ["y", "z", "x", "w"])


del _Book

class SmallSegments(Seg):
    """A percentile inside a handful of accounts puts one at 0 whatever the difference."""
    def scores(self, small, **cfg):
        labels = lambda a: "Two" if a in A[12:12 + small] else "Rest"  # noqa: E731
        args = self.data(labels=labels) + self.prof({"two": {"labels": ["Two"]}, "rest": {"labels": ["Rest"]}},
                                                    signals={"active_days": {"weight": 1}})
        rows = [[a, "2026-11-30", "active_days", 100 + i] for i, a in enumerate(A[12:] + B[12:])]
        args += ["--signals-long", write_csv(self.p("long.csv"), ["account", "date", "signal", "value"], rows)]
        if cfg:
            with open(self.p("c.json"), "w", encoding="utf-8") as fh:
                json.dump(cfg, fh)
            args += ["--config", self.p("c.json")]
        doc = self.out(args)
        m = doc["segments"]["matrices"]["two"]
        return next(w for w in m["inputs"] if w["signal"] == "active_days")["scale"], \
            [f["text"] for f in m["flags"] if "whole company" in f["text"]]

    def test_few_accounts_are_ranked_against_the_whole_company(self):
        scale, said = self.scores(2)
        self.assertIn("company-wide", scale)
        self.assertIn("fewer than 10 accounts", said[0])

    def test_ten_accounts_rank_among_themselves(self):
        self.assertEqual(self.scores(10), ("percentile", []))

    def test_the_rank_itself(self):
        rows = [{"account": a, "signal": "active days", "value": str(v), "_date": None} for a, v in
                [("X", 100), ("Y", 101)] + [(f"Z{i}", i) for i in range(98)]]
        dims = rn.detect_profile({}, [], {"columns": []}, ["active days"], None)
        cfg = rn.config({})
        snaps, specs, _ = rn.matrix_snapshots([], rows[:2], {}, dims, {}, cfg, None, ([], rows, {}))
        got = [next(iter(snaps[k][None].values())) for k in ("x", "y")]
        self.assertGreater(min(got), 95)
        alone, _, _ = rn.matrix_snapshots([], rows[:2], {}, dims, {}, cfg)
        self.assertEqual([next(iter(alone[k][None].values())) for k in ("x", "y")], [0.0, 100.0])


if __name__ == "__main__":
    unittest.main()
