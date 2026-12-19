#!/usr/bin/env python3
"""The health matrix: a score fitted to the business profile (pricing, motion, segment, product type), a signal
catalogue from the wiki, a generic long-format signals file, per-signal and whole-score calibration against churn and
contraction at a fixed lead, recommended weights with small-sample guards, profile-mismatch flags; plus the optional
renewal-opportunity and expansion-ownership checks. Planted problems and decoys.
Run: python3 -m unittest discover -s . -p "test_*.py" (from this folder)."""

import contextlib
import csv
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import renewals as rn  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SAMPLE = os.path.join(ROOT, "sample-data", "renewals")

MONTHS = ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08",
          "2026-09", "2026-10", "2026-11"]
MONTH_ENDS = ["2025-12-31", "2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31", "2026-06-30",
              "2026-07-31", "2026-08-31", "2026-09-30", "2026-10-31", "2026-11-30"]
SH = ["account", "date", "logins_30d", "logins_prev_30d", "seats_used", "seats_purchased", "open_tickets", "nps",
      "days_late"]
GREEN = ["100", "90", "50", "50", "0", "10", "0"]
CH = [f"C{i:02d}" for i in range(12)]          # churn in 2026-06
ST = [f"S{i:02d}" for i in range(28)]          # stay


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return path


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = rn.main(list(argv))
    return code, json.loads(buf.getvalue().strip().splitlines()[-1])


class Book(unittest.TestCase):
    """A small book: 12 accounts churn in 2026-06, 28 stay. Every account has a 24-month commitment contract from
    2025-12-01; churners' contracts are cancelled."""

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def p(self, name):
        return os.path.join(self.d, name)

    def book(self, churners=CH, stayers=ST, burn=None, wide=None, long=None, pricing="", contacts=None,
             extra_moves=(), values=None):
        """burn(account) -> monthly consumption against a 24,000 commitment over 24 months (1,000 a month is on
        pace); wide(account, month_end) -> a wide signal row or None; long(account, month_end) -> [(signal, value)]."""
        crow, mv, sig, lg, use = [], [], [], [], []
        for a in churners + stayers:
            churn = a in churners
            crow.append([a, f"K-{a}", "2025-12-01", "2027-12-01", "24", "yes", "60", "calendar",
                         (values or {}).get(a, "12000"), "USD",
                         "Cancelled" if churn else "", "24000" if burn else "", pricing])
            mv.append([a, "2025-12", "12000", "0", "0", "0", "0"])
            if churn:
                mv.append([a, "2026-06", "", "0", "0", "0", "12000"])
            for m, d in zip(MONTHS, MONTH_ENDS):
                if churn and m >= "2026-06":
                    continue
                row = (wide or (lambda a, d: GREEN))(a, d)
                if row is not None:
                    sig.append([a, d] + list(row))
                for s, v in (long(a, d) if long else []):
                    lg.append([a, d, s, v])
                if burn and m < "2026-12":
                    use.append([a, f"K-{a}", m, burn(a)])
        mv += [list(x) for x in extra_moves]
        args = ["--contracts", write_csv(self.p("contracts.csv"), [
            "account", "contract_id", "start", "renewal_date", "term_months", "auto_renew", "notice_days",
            "notice_basis", "annual_value", "currency", "status", "commitment", "pricing_model"], crow),
            "--arr-movements", write_csv(self.p("moves.csv"), ["account", "month", "starting", "new", "expansion",
                                                               "contraction", "churn"], mv),
            "--as-of", "2026-12-01"]
        if sig:
            args += ["--signals", write_csv(self.p("signals.csv"), SH, sig)]
        if lg:
            args += ["--signals-long", write_csv(self.p("long.csv"), ["account", "date", "signal", "value"], lg)]
        if burn:
            args += ["--usage", write_csv(self.p("usage.csv"), ["account", "contract_id", "month", "consumed"], use)]
        if contacts:
            args += ["--contacts", write_csv(self.p("contacts.csv"), ["account", "contact", "role", "last_activity",
                                                                      "left"], contacts)]
        return args

    def profile(self, **k):
        with open(self.p("profile.json"), "w", encoding="utf-8") as fh:
            json.dump(k, fh)
        return ["--profile", self.p("profile.json")]

    def go(self, args, out="out"):
        code, res = run(*args, "--out", self.p(out))
        self.assertEqual(code, 0, res)
        with open(self.p(f"{out}/health_matrix.json"), encoding="utf-8") as fh:
            hm = json.load(fh)
        with open(self.p(f"{out}/renewals_summary.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        return hm, s

    @staticmethod
    def cal(hm, signal):
        return {r["signal"]: r for r in hm["calibration"]["rows"]}[signal]

    @staticmethod
    def inp(hm, signal):
        return {r["signal"]: r for r in hm["inputs"]}[signal]

    @staticmethod
    def flags(hm, kind):
        return [f for f in hm["flags"] if f["kind"] == kind]


class NewAccounts(Book):
    """Accounts paying for under 4 months are not scored, as the definition says."""

    def rows(self, start, move=None, snapshots=("2026-11-30",), renews="", segments=False):
        args = self.book(wide=lambda a, d: ["10", "100", "5", "50", "9", "2", "60"] if a == "S00" else GREEN)
        c = args[args.index("--contracts") + 1]
        with open(c, newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        write_csv(c, rows[0] + ["renews_contract"], [r + [""] for r in rows[1:]] + [
            ["Newt", "K-N", start, "2028-10-15", "24", "yes", "60", "calendar", "9000", "USD", "", "", "", renews]])
        s = args[args.index("--signals") + 1]
        with open(s, "a", encoding="utf-8") as fh:
            for d in snapshots:
                fh.write(f"Newt,{d},10,100,2,50,0,8,0\n")
        if move:
            with open(args[args.index("--arr-movements") + 1], "a", encoding="utf-8") as fh:
                fh.write(move + "\n")
        hm = self.go(args + (self.profile(pricing="seat") if segments else []))[0]
        with open(os.path.join(self.p("out"), "at_risk.csv"), newline="", encoding="utf-8") as fh:
            risk = {r["account"] for r in csv.DictReader(fh)}
        return next(a for a in hm["accounts"] if a["account"] == "Newt"), risk

    def test_a_six_week_old_customer_gets_no_band_and_no_red_action(self):
        for fitted in (False, True):
            for move in ("Newt,2026-10,,9000,0,0,0",):
                with self.subTest(fitted=fitted, move=move):
                    a, risk = self.rows("2026-10-15", move, segments=fitted)
                    self.assertEqual((a["band"], a["score"]), (rn.NEW_BAND, None))
                    self.assertNotIn("Newt", risk)
                    with open(self.p("out/report.md"), encoding="utf-8") as fh:
                        self.assertIn("Not scored: 1 account paying for fewer than 4 months (Newt)", fh.read())
                    self.assertIn("S00", risk)

    def test_a_recent_contract_alone_keeps_the_red_and_says_to_check(self):
        # it may renew a contract the file doesn't show: hiding a Red would be worse
        self.rows("2026-10-15", segments=True)
        with open(self.p("out/at_risk.csv"), newline="", encoding="utf-8") as fh:
            why = {r["account"]: r["reasons"] for r in csv.DictReader(fh)}
        self.assertIn("first contract on file started 2026-10-15", why["Newt"])
        self.assertNotIn("first contract on file", why["S00"])

    def test_long_standing_customers_keep_their_score(self):
        for why, kw in (("old contract", {"start": "2026-05-01"}),
                        ("ARR since last year", {"start": "2026-10-15", "move": "Newt,2025-12,9000,0,0,0,0"}),
                        ("renews another contract", {"start": "2026-10-15", "renews": "K-OLD"}),
                        ("signals since spring", {"start": "2026-10-15", "snapshots": ("2026-04-30", "2026-11-30")})):
            with self.subTest(why=why):
                a, _ = self.rows(**kw)
                self.assertIn(a["band"], ("Green", "Yellow", "Red"))


class LiftTies(unittest.TestCase):
    def test_a_constant_signal_has_lift_one_in_any_row_order(self):
        pairs = [(100.0, True)] * 4 + [(100.0, False)] * 11
        self.assertEqual((rn.lowest_third_lift(pairs), rn.lowest_third_lift(pairs[::-1])), (1.0, 1.0))

    def test_accounts_tied_at_the_cut_share_the_places_left(self):
        pairs = [(1, True), (5, True), (5, False), (5, False), (5, False), (9, False)]   # 2 places: one 1, one of the 5s
        for order in (pairs, pairs[::-1]):
            self.assertEqual(rn.lowest_third_lift(order), 1.88)       # (1 + 1/4) / 2 over 2/6

    def test_without_ties_it_is_the_plain_third(self):
        self.assertEqual(rn.lowest_third_lift([(1, True), (2, False), (3, True), (4, False), (5, False), (6, False)]), 1.5)


class OutcomeKinds(Book):
    def test_kinds_add_to_the_score_rows_events_and_the_rest_are_counted(self):
        # X0 left two months after it started; X1 had no snapshot before it left
        moves = [["X0", "2026-04", "", "900", "0", "0", "0"], ["X0", "2026-06", "", "0", "0", "0", "900"],
                 ["X1", "2025-12", "900", "0", "0", "0", "0"], ["X1", "2026-08", "", "0", "0", "0", "900"]]
        cal = self.go(self.book(extra_moves=moves))[0]["calibration"]
        self.assertEqual(sum(cal["events"].values()), cal["score"]["events"])
        self.assertEqual((cal["events"], cal["excluded_new"], cal["events_without_score"]), ({"churn": 12}, 1, 1))


class Advice(Book):
    def test_a_misspelt_key_inside_a_signal_is_named(self):
        code, msg = run(*self.book(), *self.profile(signals={"visits": {"weigth": 4}}), "--as-of",
                        "2026-12-01", "--out", self.p("o"))
        self.assertEqual(code, 1)
        self.assertIn("weigth", msg["error"])

    def test_missing_signals_are_named_as_the_catalogue_names_them(self):
        ids = {c["id"] for c in rn.CATALOGUE}
        for prof in ({"motion": "plg"}, {"product": "api", "pricing": "marketplace"}):
            hm = self.go(self.book() + self.profile(**prof))[0]
            for f in hm["flags"]:
                if f["kind"] == "missing":
                    self.assertIn(f["text"].rsplit("(", 1)[1].rstrip(")"), ids)


class Catalogue(unittest.TestCase):
    def test_every_entry_has_a_wiki_source_and_applies_rule(self):
        ids = {c["id"] for c in rn.CATALOGUE}
        for need in ("usage", "seat_utilisation", "support", "nps", "late_payment", "champion", "commitment_burn",
                     "api_keys_active", "products_used", "integrations_live", "milestone_progress",
                     "active_users_trend", "plan_limit_used", "csm_sentiment"):
            self.assertIn(need, ids)
        for c in rn.CATALOGUE:
            self.assertIn("davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/", c["source"],
                          c["id"])
            self.assertIn(c["evidence"], ("operator", "company", "practitioner", "filing", "research", "vendor",
                                          "survey", "pack default"), c["id"])

    def test_which_signals_fit_which_profile(self):
        fits = lambda s, **p: rn.fits_profile(s, {k: {"value": v, "how": "stated"} for k, v in p.items()})  # noqa
        self.assertTrue(fits("seat_utilisation", pricing="seat"))
        self.assertFalse(fits("seat_utilisation", pricing="usage"))
        self.assertTrue(fits("commitment_burn", pricing="hybrid"))
        self.assertFalse(fits("commitment_burn", pricing="seat"))
        self.assertTrue(fits("api_keys_active", product="api"))
        self.assertFalse(fits("api_keys_active", product="application"))
        self.assertTrue(fits("milestone_progress", pricing="services-heavy"))
        self.assertTrue(fits("active_users_trend", motion="plg"))
        self.assertFalse(fits("active_users_trend", motion="sales-led"))
        for s in ("support", "late_payment", "champion", "nps", "csm_sentiment"):
            self.assertTrue(fits(s, pricing="usage", motion="plg", segment="smb", product="api"), s)


class Compatibility(Book):
    # sha1 of each output on the pack's sample data, made by the script before the health matrix existed
    FROZEN = {"at_risk.csv": "d1078c16858c25f49948394036e27cd327bded0f",
              "renewal_calendar.csv": "30de6fe74d11271817792a0aba8470b27ea099b1",
              "renewals_summary.json": "5137bf1bc1e962e97d0fdf3b549ae3b2d1ea5f1f",
              # report.md, retention.csv and usage_burn.csv changed on purpose when NRR and GRR gained the trailing
              # 12-month headline (window columns and rows) and burn its commitment period columns (2026-12-18)
              "report.md": "1799fb8215bbd98ac6bb487f5ab654c53b844a56",
              "retention.csv": "ddf581b0e700b76077d6f39d29f66d00d679137e",
              "uplift.csv": "d6c834bc8eb96dc36e654470a185a4d096794145",
              "usage_burn.csv": "0bcada9d406cd6e98422c71603fda0b8f7f5c2ca"}

    @unittest.skipUnless(os.path.isdir(SAMPLE), "sample data not alongside")
    def test_no_profile_and_old_columns_give_todays_outputs_byte_for_byte(self):
        args = ["--contracts", os.path.join(SAMPLE, "contracts.csv"), "--doc-extract",
                os.path.join(SAMPLE, "doc_extract"), "--arr-movements", os.path.join(SAMPLE, "arr_movements.csv"),
                "--signals", os.path.join(SAMPLE, "health_signals.csv"), "--contacts",
                os.path.join(SAMPLE, "contacts.csv"), "--usage", os.path.join(SAMPLE, "usage.csv"),
                "--as-of", "2026-12-01"]
        hm, _ = self.go(args)
        for name, sha in self.FROZEN.items():
            with open(self.p(f"out/{name}"), "rb") as fh:
                data = fh.read()
            if name == "renewals_summary.json":   # the customer checks came later: every older key must be unchanged
                s = json.loads(data)
                for k in ("adoption_depth", "contact_only_at_renewal", "churn_not_classified"):
                    s.pop(k)
                for x in s["arr_at_stake"]:
                    x.pop("allowed_contracts")   # so did the number of contracts behind "Cap allows"
                for k in ("headline", "trailing_12m", "quarterly"):   # and the trailing 12-month NRR and GRR
                    s["retention"].pop(k)
                for k in ("latest_month", "latest_quarter"):          # with each row's window
                    for w in ("window", "window_start", "window_end"):
                        s["retention"][k].pop(w)
                for k in ("measured_against", "rule"):               # and burn's commitment period
                    s["usage"].pop(k)
                data = json.dumps(s, indent=1).encode()
            if name == "report.md":
                head, rest = data.decode().split("## Adoption depth, contact and churn reasons\n")
                data = (head + "## Data notes" + rest.split("## Data notes", 1)[1]).encode()
            self.assertEqual(hashlib.sha1(data).hexdigest(), sha, f"{name} changed")
        self.assertEqual(hm["mode"], "pack default")
        self.assertTrue(os.path.isfile(self.p("out/health_matrix.md")))

    def test_legacy_matrix_scores_equal_the_health_scores(self):
        hm, s = self.go(self.book())
        self.assertEqual(hm["mode"], "pack default")
        self.assertNotIn("health_matrix", s)
        w = self.inp(hm, "usage")
        self.assertEqual((w["weight"], w["in_score"]), (30, True))


class ProfileMismatch(Book):
    def test_seat_utilisation_for_a_usage_priced_company_is_flagged_and_left_out(self):
        hm, s = self.go(self.book(burn=lambda a: "1000") + self.profile(pricing="usage"))
        self.assertEqual(hm["mode"], "fitted to your profile")
        self.assertEqual(hm["profile"]["pricing"], {"value": "usage", "how": "stated"})
        seat = self.inp(hm, "seat_utilisation")
        self.assertEqual((seat["fits_profile"], seat["weight"], seat["in_score"]), (False, 0, False))
        mm = [f for f in self.flags(hm, "mismatch") if f["signal"] == "seat_utilisation"]
        self.assertEqual(len(mm), 1)
        self.assertIn("usage", mm[0]["text"])
        self.assertTrue(self.inp(hm, "commitment_burn")["in_score"])
        self.assertIn("health_matrix", s)

    def test_decoy_seat_signal_for_a_seat_company_is_not_flagged(self):
        hm, _ = self.go(self.book() + self.profile(pricing="seat", motion="sales-led"))
        self.assertEqual(self.flags(hm, "mismatch"), [])
        self.assertTrue(self.inp(hm, "seat_utilisation")["in_score"])
        missing = {f["signal"] for f in self.flags(hm, "missing")}
        self.assertNotIn("active_users_trend", missing)    # PLG signals are not asked of a sales-led company
        self.assertNotIn("commitment_burn", missing)

    def test_detected_pricing_only_flags_without_changing_weights(self):
        hm, s = self.go(self.book(burn=lambda a: "1000"))
        self.assertEqual(hm["mode"], "pack default")
        self.assertTrue(hm["profile"]["pricing"]["how"].startswith("detected"))
        self.assertEqual(hm["profile"]["motion"]["how"], "not stated")
        self.assertTrue(self.inp(hm, "seat_utilisation")["in_score"])     # weights unchanged without a profile
        self.assertFalse(self.inp(hm, "commitment_burn")["in_score"])
        self.assertNotIn("health_matrix", s)

    def test_api_product_without_adoption_inputs_is_told_what_is_missing(self):
        hm, _ = self.go(self.book() + self.profile(product="api"))
        missing = {f["signal"] for f in self.flags(hm, "missing")}
        self.assertTrue({"api_keys_active", "integrations_live"} <= missing, missing)

    def test_bad_profile_is_a_json_error(self):
        for bad in ({"pricing": "per-seat-ish"}, {"colour": "blue"}, {"signals": {"x": {"scale": "log"}}}):
            with self.subTest(bad=bad):
                code, res = run(*(self.book() + self.profile(**bad)), "--out", self.p("o"))
                self.assertEqual(code, 1)
                self.assertIn("profile", res["error"])


class UsageBurnRisk(Book):
    """A usage company whose real risk is a slow commitment burn: churners use 25% of the pace, logins look fine."""

    SLOW_NOW = ["S00", "S01", "S02"]

    def burn(self, a):
        return "250" if a in CH or a in self.SLOW_NOW else "1000"

    def wide(self, a, d):
        if a in self.SLOW_NOW:     # current slow-burn accounts look healthy on the pack's signals
            return ["100", "90", "50", "50", "1", "7", "0"]
        return GREEN

    def test_calibration_finds_burn_and_not_logins(self):
        hm, _ = self.go(self.book(burn=self.burn, wide=self.wide) + self.profile(pricing="usage"))
        cal = hm["calibration"]
        self.assertEqual(cal["lead_days"], 120)
        burn = self.cal(hm, "commitment_burn")
        self.assertEqual(burn["verdict"], "predicts")
        self.assertGreaterEqual(burn["auc"], 0.9)
        self.assertEqual(self.cal(hm, "usage")["verdict"], "predicts nothing")
        self.assertEqual(cal["recommended_weights"]["commitment_burn"], 100)
        self.assertEqual(cal["recommended_weights"]["usage"], 0)
        self.assertIn("in-sample", cal["recommendation_note"])

    def test_at_risk_uses_the_matrix(self):
        legacy, s0 = self.go(self.book(burn=self.burn, wide=self.wide), out="legacy")
        self.assertFalse(set(self.SLOW_NOW) & set(s0["at_risk"]))
        hm, s = self.go(self.book(burn=self.burn, wide=self.wide) + self.profile(pricing="usage",
                                                                               weights="recommended"))
        self.assertEqual(hm["weights_used"], "recommended")
        self.assertTrue(set(self.SLOW_NOW) <= set(s["at_risk_action"]), s["at_risk"])
        acct = {r["account"]: r for r in hm["accounts"]}
        self.assertEqual(acct["S00"]["band"], "Red")
        with open(self.p("out/report.md"), encoding="utf-8") as fh:
            self.assertIn("## Health matrix", fh.read())


class NoPredictiveValue(Book):
    def test_a_signal_with_no_predictive_value_is_flagged_and_gets_no_weight(self):
        # webinar attendance alternates the same way for churners and stayers; the logins trend really separates
        long = lambda a, d: [("webinars_attended", str(int(a[1:]) % 4))]  # noqa: E731
        wide = lambda a, d: (["20", "100", "50", "50", "0", "10", "0"] if a in CH else GREEN)  # noqa: E731
        hm, _ = self.go(self.book(long=long, wide=wide))
        self.assertEqual(hm["mode"], "fitted to your profile")      # a long signal makes it a fitted matrix
        web = self.cal(hm, "webinars_attended")
        self.assertEqual(web["verdict"], "predicts nothing")
        self.assertEqual(hm["calibration"]["recommended_weights"]["webinars_attended"], 0)
        self.assertTrue(any(f["signal"] == "webinars_attended" for f in self.flags(hm, "predicts nothing")))
        self.assertEqual(self.cal(hm, "usage")["verdict"], "predicts")    # decoy: the real signal is not flagged
        self.assertFalse(any(f["signal"] == "usage" for f in self.flags(hm, "predicts nothing")))
        self.assertEqual(self.inp(hm, "webinars_attended")["scale"], "percentile")

    def test_a_signal_pointing_the_wrong_way_is_named(self):
        # churners file fewer tickets: "more tickets is worse" points the wrong way here
        wide = lambda a, d: (["100", "90", "50", "50", "0", "10", "0"] if a in CH else  # noqa: E731
                             ["100", "90", "50", "50", "5", "10", "0"])
        hm, _ = self.go(self.book(wide=wide))
        self.assertEqual(self.cal(hm, "support")["verdict"], "points the wrong way")
        self.assertTrue(any(f["signal"] == "support" for f in self.flags(hm, "wrong direction")))

    def test_champion_is_current_only_so_not_tested(self):
        contacts = [[a, f"P{a}", "Champion", "2026-11-20", ""] for a in ST]
        hm, _ = self.go(self.book(contacts=contacts))
        self.assertEqual(self.cal(hm, "champion")["verdict"], "not tested")


class Contraction(Book):
    def test_contraction_counts_once_per_account_and_only_above_the_share(self):
        extra = [["S00", "2026-06", "", "0", "0", "3600", "0"],     # 30% of 12,000: an outcome
                 ["S01", "2026-06", "", "0", "0", "1200", "0"],     # 10%: not an outcome
                 ["C00", "2026-05", "", "0", "0", "3600", "0"]]     # shrinks, then churns: one outcome
        hm, _ = self.go(self.book(extra_moves=extra) + self.profile(pricing="seat"))
        cal = hm["calibration"]
        self.assertEqual(cal["events"], {"churn": 11, "contraction": 2})
        self.assertEqual(cal["score"]["accounts"], 40)
        self.assertEqual(cal["score"]["events"], 13)


class ScoreInUse(Book):
    def test_recommended_weights_get_their_own_in_sample_row(self):
        burn = lambda a: "250" if a in CH else "1000"  # noqa: E731
        hm, _ = self.go(self.book(burn=burn) + self.profile(pricing="usage", weights="recommended"))
        row = hm["calibration"]["score_in_use"]
        self.assertEqual(row["weights"], "recommended")
        self.assertIn("in-sample", row["note"])
        self.assertGreaterEqual(row["auc"], 0.9)
        with open(self.p("out/health_matrix.md"), encoding="utf-8") as fh:
            self.assertIn("score in use (recommended weights, in-sample)", fh.read())

    def test_a_small_sample_signal_keeps_its_start_weight(self):
        burn = lambda a: "250" if a in CH else "1000"  # noqa: E731
        long = lambda a, d: [("qbr_held", "1")] if a in ("S00", "S01", "C00") else []  # noqa: E731
        hm, _ = self.go(self.book(burn=burn, long=long) + self.profile(pricing="usage", weights="recommended"))
        self.assertEqual(self.cal(hm, "qbr_held")["verdict"], "small sample")
        self.assertEqual(self.inp(hm, "qbr_held")["weight"], 10)

    def test_fitted_report_describes_the_matrix_score(self):
        burn = lambda a: "250" if a in CH else "1000"  # noqa: E731
        self.go(self.book(burn=burn) + self.profile(pricing="usage"))
        with open(self.p("out/report.md"), encoding="utf-8") as fh:
            rep = fh.read()
        risk = rep.split("## Accounts at risk")[1].split("## ")[0]
        self.assertIn("health matrix", risk)
        self.assertNotIn("[pack default, unsourced]", risk)


class SupportByTier(Book):
    def test_tickets_are_ranked_within_the_account_value_tier(self):
        values = {a: ("60000" if i % 3 == 0 else "6000") for i, a in enumerate(CH + ST)}
        hm, _ = self.go(self.book(values=values) + self.profile(pricing="seat"))
        i = self.inp(hm, "support_by_tier")
        self.assertEqual((i["direction"], i["weight"], i["in_score"]), ("lower", 0, False))
        self.assertIn("tier", i["scale"])
        self.assertNotEqual(self.cal(hm, "support_by_tier")["verdict"], "not tested")


class SmallHistory(Book):
    def test_too_small_history_gives_no_recommended_weights(self):
        hm, _ = self.go(self.book(churners=CH[:4], stayers=ST[:6], burn=lambda a: "250" if a in CH else "1000")
                        + self.profile(pricing="usage"))
        cal = hm["calibration"]
        self.assertTrue(cal["small_sample"])
        self.assertIsNone(cal["recommended_weights"])
        self.assertIn("too small", cal["recommendation_note"])
        self.assertEqual(self.cal(hm, "commitment_burn")["verdict"], "small sample")

    def test_recommended_weights_requested_on_small_history_keep_the_start_weights(self):
        hm, _ = self.go(self.book(churners=CH[:4], stayers=ST[:6]) + self.profile(weights="recommended"))
        self.assertEqual(hm["weights_used"], "start")
        self.assertTrue(any("too small" in f["text"] for f in self.flags(hm, "note")))


class LongFormat(Book):
    def test_long_file_given_as_signals_is_read_as_long(self):
        long = lambda a, d: [("csm_sentiment", "red" if a in CH else "green")]  # noqa: E731
        args = self.book(long=long, wide=lambda a, d: None)
        args[args.index("--signals-long")] = "--signals"
        hm, _ = self.go(args)
        self.assertEqual(self.inp(hm, "csm_sentiment")["scale"], "score")
        self.assertEqual(self.cal(hm, "csm_sentiment")["verdict"], "predicts")
        self.assertTrue(any(f["signal"] == "csm_sentiment" for f in self.flags(hm, "note")))   # circular input

    def test_custom_lower_is_healthier_signal_and_percentile(self):
        long = lambda a, d: [("failed_jobs", "40" if a in CH else str(int(a[1:]) % 5))]  # noqa: E731
        hm, _ = self.go(self.book(long=long) + self.profile(signals={"failed_jobs": {"direction": "lower",
                                                                                   "weight": 15}}))
        i = self.inp(hm, "failed_jobs")
        self.assertEqual((i["direction"], i["weight"], i["scale"]), ("lower", 15, "percentile"))
        self.assertEqual(self.cal(hm, "failed_jobs")["verdict"], "predicts")

    def test_rounding_for_display_makes_no_ties_in_the_ranking(self):
        # 95.98% and 96.03% of the month before both print as 96.0; every account that left is the lower one
        def long(a, d):
            return [("active_users_trend", f"{1e6 * (0.9598 if a in CH else 0.9603) ** MONTH_ENDS.index(d):.4f}")]
        hm, _ = self.go(self.book(long=long) + self.profile(motion="plg"))
        self.assertEqual({r["signals"].get("active_users_trend") for r in hm["accounts"]} - {None}, {96.0})
        self.assertEqual(self.cal(hm, "active_users_trend")["auc"], 1.0)

    def test_key_integrations_and_milestones_become_shares(self):
        def long(a, d):
            done = "0" if a in CH else "1"
            return [("salesforce", done), ("slack", "1"), ("go_live", done), ("first_report", "1")]
        hm, _ = self.go(self.book(long=long) + self.profile(pricing="services-heavy",
                                                           key_integrations=["Salesforce", "Slack"],
                                                           success_milestones=["go_live", "first_report"]))
        acct = {r["account"]: r for r in hm["accounts"]}
        self.assertEqual(acct["S01"]["signals"]["integrations_live"], 100.0)
        self.assertEqual(self.cal(hm, "milestone_progress")["verdict"], "predicts")
        self.assertNotIn("go_live", {r["signal"] for r in hm["inputs"]})   # folded into milestone_progress

    def test_markdown_follows_the_spec_sections(self):
        hm, _ = self.go(self.book(burn=lambda a: "1000") + self.profile(pricing="usage", segment="enterprise"))
        with open(self.p("out/health_matrix.md"), encoding="utf-8") as fh:
            md = fh.read()
        for h in ("## 1. Definition", "## 2. Inputs and weights", "## 3. Bands and actions", "## 4. Calibration",
                  "## Profile", "## Flags", "## Accounts"):
            self.assertIn(h, md)
        self.assertIn("executive sponsor", md)       # the enterprise action row


OH = ["opportunity_id", "account", "type", "stage", "created_date", "close_date", "owner", "owner_role", "segment",
      "contract_id"]


class Opportunities(Book):
    def contracts(self):
        return ["--contracts", write_csv(self.p("c.csv"), [
            "account", "contract_id", "start", "renewal_date", "term_months", "auto_renew", "annual_value",
            "currency", "pricing_model"], [
            ["A", "K1", "2026-03-01", "2027-03-01", "12", "yes", "1000", "USD", ""],    # opp created 2026-11-20: late
            ["B", "K2", "2026-04-01", "2027-04-01", "12", "yes", "1000", "USD", ""],    # no renewal opp
            ["C", "K3", "2026-05-01", "2027-05-01", "12", "yes", "1000", "USD", ""],    # created at close: fine
            ["D", "K4", "2026-01-01", "", "", "yes", "50", "USD", "pay as you go"],     # self-serve: never flagged
            ["E", "K5", "2026-01-01", "2028-01-01", "24", "yes", "1000", "USD", ""],    # far out: not yet due
        ]), "--as-of", "2026-12-01"]

    def opps(self, rows):
        return ["--opportunities", write_csv(self.p("o.csv"), OH, rows)]

    ROWS = [["O1", "A", "Renewal", "Open", "2026-11-20", "2027-03-01", "Ana", "CSM", "SMB", "K1"],
            ["O2", "C", "New business", "Closed won", "2026-04-20", "2026-04-28", "Al", "AE", "SMB", "K3"],
            ["O3", "C", "Renewal", "Open", "2026-04-28", "2027-05-01", "Cy", "CSM", "SMB", "K3"],
            ["O4", "B", "New business", "Closed won", "2026-03-10", "2026-03-25", "Al", "AE", "SMB", "K2"],
            ["X1", "A", "Expansion", "Open", "2026-10-01", "2026-12-20", "Ana", "CSM", "SMB", ""],
            ["X2", "B", "Upsell", "Open", "2026-10-02", "2026-12-20", "Ben", "CSM", "SMB", ""],
            ["X3", "C", "Cross-sell", "Open", "2026-10-03", "2026-12-20", "Al", "AE", "SMB", ""],
            ["X4", "E", "Expansion", "Open", "2026-10-04", "2026-12-20", "Eve", "", "Enterprise", ""],
            ["X5", "E", "Expansion", "Open", "2026-10-05", "2026-12-20", "Ed", "AM", "Enterprise", ""]]

    def go_opps(self, extra=()):
        code, res = run(*(self.contracts() + self.opps(self.ROWS) + list(extra)), "--out", self.p("out"))
        self.assertEqual(code, 0, res)
        with open(self.p("out/renewals_summary.json"), encoding="utf-8") as fh:
            return json.load(fh)["opportunities"]

    def test_renewal_opportunity_missing_late_and_not_created_at_close(self):
        o = self.go_opps()
        self.assertEqual(o["renewal_lead_days"], 120)
        self.assertEqual(o["renewal_missing"], ["K2"])
        self.assertEqual(o["renewal_late"], ["K1"])
        self.assertEqual(o["not_created_at_close"], ["O4"])
        for decoy in ("K3", "K4", "K5"):
            self.assertNotIn(decoy, o["renewal_missing"] + o["renewal_late"])
        self.assertNotIn("O2", o["not_created_at_close"])

    def test_a_renewal_naming_another_contract_does_not_count(self):
        rows = [{"contract_id": c, "account": "Elm", "status": "open", "renewal_date": ren, "days_to_renewal": n,
                 "_c": {"pricing_model": "", "fields": {"start_date": {"status": "found", "value": rn.to_date(st)}}}}
                for c, st, ren, n in (("E1", "2024-12-31", "2026-12-31", 30), ("E2", "2026-09-01", "2027-03-01", 90))]
        opp = lambda i, kind, cid, made, close, won: {  # noqa: E731
            "opportunity_id": i, "account": "Elm", "contract_id": cid, "stage": "", "owner": "", "_kind": kind,
            "_won": won, "_created": rn.to_date(made), "_close": rn.to_date(close)}
        opps = [opp("R1", "renewal", "E1", "2025-01-02", "2026-12-31", False), opp("N2", "new", "", "2026-06-01", "2026-08-30", True)]
        oc = rn.opportunity_checks(rows, opps, rn.to_date("2026-12-01"), None)
        self.assertEqual([(r["contract_id"], r["flag"]) for r in oc["renewals"]],
                         [("E1", "On time"), ("E2", "No renewal opportunity")])
        self.assertEqual([x["opportunity_id"] for x in oc["at_close"]], ["N2"])
        opps.append(opp("R2", "renewal", "E2", "2026-08-30", "2027-03-01", False))       # its own renewal: quiet
        oc = rn.opportunity_checks(rows, opps, rn.to_date("2026-12-01"), None)
        self.assertEqual((oc["renewals"][1]["flag"], oc["at_close"]), ("On time", []))

    def test_expansion_ownership_without_a_rule(self):
        o = self.go_opps()
        self.assertEqual(o["expansion_no_owner_role"], ["X4"])
        self.assertEqual(o["expansion_mixed_owner"], ["X3"])      # SMB: 2 CSM, 1 AE; the minority is named
        self.assertNotIn("X5", o["expansion_mixed_owner"])        # decoy: the only enterprise role given

    def test_expansion_ownership_against_a_rule(self):
        o = self.go_opps(self.profile(expansion_owner={"smb": "csm", "enterprise": "am"}))
        self.assertEqual(o["expansion_off_rule"], ["X3"])
        self.assertEqual(o["expansion_mixed_owner"], [])

    def test_without_opportunities_nothing_changes(self):
        code, res = run(*self.contracts(), "--out", self.p("out"))
        self.assertEqual(code, 0, res)
        with open(self.p("out/renewals_summary.json"), encoding="utf-8") as fh:
            self.assertNotIn("opportunities", json.load(fh))
        self.assertFalse(os.path.exists(self.p("out/renewal_opportunities.csv")))


if __name__ == "__main__":
    unittest.main()
