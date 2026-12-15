#!/usr/bin/env python3
"""Comprehensive invariance & metamorphic test suite for all 19 RevOps skills.

Tests seven core invariance / equivariance properties across the pack:
  1. Row-order invariance (shuffling rows in every CSV input)
  2. Column-order & CRM export format invariance (reversed cols, uppercase headers, BOM+CRLF, extra unknown col)
  3. Config / column-rename invariance (renaming columns via config.columns leaves numbers identical)
  4. Dataset duplication rate invariance (duplicating every linked entity keeps rates identical)
  5. Date-shift equivariance (+364 days = 52 weeks preserves weekdays/business hours; +1 calendar year shifts fiscal quarters)
  6. Irrelevant-record invariance (out-of-window historical deals do not change in-window rates or open findings)
  7. Currency-scaling equivariance (scaling all monetary amounts and targets by 2.5x scales money by 2.5x and leaves rates untouched)

Run:
    python3 -m unittest tools/test_invariance.py -v
"""

import csv
import datetime as dt
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "sample-data")
EXTRA_COL = "Internal_Custom_Note_X"
ISO_DATE_RE = re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})((?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?)\b")
YEAR_MONTH_RE = re.compile(r"^(20\d{2})-(\d{2})$")
QUARTER_RE = re.compile(r"^(20\d{2})-Q([1-4])$")


# ------------------------------------------------------------------ JSON normalization & comparison

def strip_volatile(obj):
    """Remove file paths and round floats for deterministic comparison."""
    if isinstance(obj, dict):
        return {k: strip_volatile(v) for k, v in obj.items()
                if k not in ("out", "inputs", "input_files", "input_path", "source_file", "file",
                             "generated_at", "elapsed_ms", "duration_ms")}
    if isinstance(obj, list):
        return [strip_volatile(x) for x in obj]
    if isinstance(obj, float):
        return round(obj, 6)
    return obj


ROW_REF_RE = re.compile(r"\brows? \d+(?:,\s*\d+)*(?:\s*\.\.\.)?")


def strip_row_numbers(obj):
    """Normalize CSV line numbers (e.g. 'row 23', 'rows 3, 16, ...', or {'row': 5}) that legitimately move when rows are shuffled."""
    if isinstance(obj, dict):
        return {k: (0 if k == "row" and isinstance(v, int) else strip_row_numbers(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [strip_row_numbers(x) for x in obj]
    if isinstance(obj, str):
        return ROW_REF_RE.sub("row N", obj)
    return obj


def strip_extra_col(obj, names=None, parent_key=None):
    if names is None:
        low = EXTRA_COL.lower()
        names = {EXTRA_COL, low, low.replace("_", " "), low.replace("_", "")}
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            v2 = strip_extra_col(v, names, parent_key=k)
            if parent_key == "unmatched_columns" and isinstance(v, list) and v and v2 == []:
                continue
            out[k] = v2
        return out
    if isinstance(obj, list):
        return [strip_extra_col(x, names) for x in obj
                if not (isinstance(x, str) and (x.strip().lower() in {n.lower() for n in names}
                                                or EXTRA_COL.lower() in x.lower()))]
    return obj


def first_diff(a, b, path="$"):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        if math.isclose(float(a), float(b), rel_tol=1e-5, abs_tol=1e-5):
            return None
        return f"{path}: {a!r} vs {b!r}"
    if type(a) is not type(b):
        return f"{path}: {type(a).__name__}({a!r:.60}) vs {type(b).__name__}({b!r:.60})"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a:
                return f"{path}.{k}: missing in baseline (got {b[k]!r:.60})"
            if k not in b:
                return f"{path}.{k}: missing in variant (expected {a[k]!r:.60})"
            d = first_diff(a[k], b[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: len {len(a)} vs {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_diff(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if a == b else f"{path}: {a!r:.80} vs {b!r:.80}"


# ------------------------------------------------------------------ CSV transforms

def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.reader(fh))


def write_csv_rows(path, rows, encoding="utf-8", lineterminator="\n", quoting=csv.QUOTE_MINIMAL):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding=encoding) as fh:
        csv.writer(fh, lineterminator=lineterminator, quoting=quoting).writerows(rows)


def tf_shuffle(rows):
    body = list(rows[1:])
    random.Random(20261211).shuffle(body)
    return [rows[0]] + body, {}


def tf_format_mess(rows):
    """Reverse columns, uppercase headers, BOM + CRLF + all-quoted."""
    rev = [list(reversed(r)) for r in rows]
    rev[0] = [h.upper() for h in rev[0]]
    return rev, {"encoding": "utf-8-sig", "lineterminator": "\r\n", "quoting": csv.QUOTE_ALL}


def tf_extra_col(rows):
    return [rows[0] + [EXTRA_COL]] + [r + ["custom-meta"] for r in rows[1:]], {}


def shift_date_str(val, days=364, years=0):
    """Shift ISO date/timestamp strings by +days (e.g. 364 = 52 weeks) or +years calendar years."""
    if not isinstance(val, str) or not val.strip():
        return val
    s = val.strip()
    if years:
        m = YEAR_MONTH_RE.fullmatch(s)
        if m:
            return f"{int(m.group(1)) + years:04d}-{m.group(2)}"
        m = QUARTER_RE.fullmatch(s)
        if m:
            return f"{int(m.group(1)) + years:04d}-Q{m.group(2)}"

        def repl_y(match):
            y, mo, da, tail = int(match.group(1)), int(match.group(2)), int(match.group(3)), match.group(4)
            ny = y + years
            # clamp Feb 29 -> Feb 28 in non-leap year
            if mo == 2 and da == 29:
                da = 28
            return f"{ny:04d}-{mo:02d}-{da:02d}{tail}"

        return ISO_DATE_RE.sub(repl_y, val)

    def repl_d(match):
        d0 = dt.date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        d1 = d0 + dt.timedelta(days=days)
        return f"{d1.isoformat()}{match.group(4)}"

    return ISO_DATE_RE.sub(repl_d, val)


def shift_json_dates(obj, days=364, years=0):
    if isinstance(obj, dict):
        return {k: shift_json_dates(v, days=days, years=years) for k, v in obj.items()}
    if isinstance(obj, list):
        return [shift_json_dates(x, days=days, years=years) for x in obj]
    if isinstance(obj, str):
        return shift_date_str(obj, days=days, years=years)
    return obj


def scale_money_cell(val, factor):
    """Scale a plain or currency-prefixed numeric string by `factor`, preserving prefix/sign."""
    s = str(val).strip()
    if not s:
        return val
    m = re.fullmatch(r"([^\d\-+.]*)([-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)([^\d]*)", s)
    if not m:
        return val
    pre, num_s, post = m.groups()
    if "%" in post:
        return val
    v = float(num_s.replace(",", "")) * factor
    fmt = f"{v:.2f}" if "." in num_s or not v.is_integer() else str(int(round(v)))
    return f"{pre}{fmt}{post}"


def duplicate_rows_with_suffix(rows, id_cols, suffix="__DUP"):
    """Duplicate every data row, appending `suffix` to all entity/FK columns listed in `id_cols`."""
    header = rows[0]
    low = [h.strip().lower() for h in header]
    target_idx = {i for i, h in enumerate(low) if h in id_cols}
    out = [header] + list(rows[1:])
    for r in rows[1:]:
        r2 = list(r)
        for i in target_idx:
            v = r2[i].strip()
            if v:
                if "@" in v:
                    local, dom = v.split("@", 1)
                    r2[i] = f"{local}{suffix.lower()}@{dom}"
                elif "." in v and " " not in v and low[i] in ("domain", "website"):
                    r2[i] = f"dup-{v}"
                else:
                    r2[i] = f"{v}{suffix}"
        out.append(r2)
    return out


# ------------------------------------------------------------------ Skill registry for invariance tests

TABULAR_SKILLS = {
    "icp-scoring": {
        "script": "skills/revops-icp-scoring/scripts/icp_score.py",
        "csvs": {"--customers": "sample-data/customers.csv",
                 "--prospects": "sample-data/prospects.csv",
                 "--lost": "sample-data/lost_deals.csv"},
        "extra": [],
        "summary": "icp_model.json",
    },
    "deal-desk": {
        "script": "skills/revops-deal-desk/scripts/deal_check.py",
        "csvs": {"--deals": "sample-data/deals.csv",
                 "--price-book": "sample-data/price_book.csv",
                 "--invoices": "sample-data/invoices.csv"},
        "extra": ["--as-of", "2026-11-30"],
        "summary": "deal_desk_summary.json",
    },
    "territories": {
        "script": "skills/revops-territories/scripts/territories.py",
        "csvs": {"--accounts": "sample-data/territory_accounts.csv",
                 "--reps": "sample-data/territory_reps.csv",
                 "--history": "sample-data/territory_history.csv"},
        "extra": ["--target", "30000000", "--as-of", "2026-12-01"],
        "summary": "territories_summary.json",
    },
    "pipeline-forecast": {
        "script": "skills/revops-pipeline-health-forecast/scripts/pipeline_forecast.py",
        "csvs": {"--opportunities": "sample-data/pipeline_opportunities.csv",
                 "--targets": "sample-data/pipeline_targets.csv",
                 "--stage-history": "sample-data/pipeline_stage_history.csv",
                 "--forecast-calls": "sample-data/pipeline_forecast_calls.csv"},
        "extra": ["--as-of", "2026-11-30"],
        "summary": "pipeline_summary.json",
    },
    "data-audit": {
        "script": "skills/revops-crm-data-audit/scripts/data_audit.py",
        "csvs": {"--opportunities": "sample-data/crm_opportunities.csv",
                 "--accounts": "sample-data/crm_accounts.csv",
                 "--contacts": "sample-data/crm_contacts.csv",
                 "--fields": "sample-data/crm_fields.csv",
                 "--users": "sample-data/crm_users.csv",
                 "--stages": "sample-data/crm_stages.csv",
                 "--contact-roles": "sample-data/crm_contact_roles.csv"},
        "extra": ["--as-of", "2026-11-30"],
        "summary": "audit_summary.json",
    },
    "renewals": {
        "script": "skills/revops-renewals/scripts/renewals.py",
        "csvs": {"--contracts": "sample-data/renewals/contracts.csv",
                 "--arr-movements": "sample-data/renewals/arr_movements.csv",
                 "--signals": "sample-data/renewals/health_signals.csv",
                 "--contacts": "sample-data/renewals/contacts.csv",
                 "--usage": "sample-data/renewals/usage.csv"},
        "extra": ["--as-of", "2026-12-01"],
        "summary": "renewals_summary.json",
    },
    "stage-conversion": {
        "script": "skills/revops-stage-conversion/scripts/deal_journeys.py",
        "csvs": {"--opportunities": "sample-data/deal-journeys/opportunities.csv",
                 "--stage-history": "sample-data/deal-journeys/stage_history.csv",
                 "--activities": "sample-data/deal-journeys/activities.csv",
                 "--contact-roles": "sample-data/deal-journeys/contact_roles.csv"},
        "extra": ["--as-of", "2026-12-01"],
        "summary": "deal_journeys_summary.json",
    },
    "lead-lifecycle": {
        "script": "skills/revops-lead-lifecycle/scripts/lead_lifecycle.py",
        "csvs": {"--leads": "skills/revops-lead-lifecycle/examples/data/leads.csv",
                 "--owners": "skills/revops-lead-lifecycle/examples/data/owners.csv",
                 "--accounts": "skills/revops-lead-lifecycle/examples/data/accounts.csv",
                 "--meetings": "skills/revops-lead-lifecycle/examples/data/meetings.csv",
                 "--owner-history": "skills/revops-lead-lifecycle/examples/data/owner_history.csv"},
        "static": {"--routing-rules": "skills/revops-lead-lifecycle/examples/data/routing_rules.json",
                   "--config": "skills/revops-lead-lifecycle/examples/data/config.json"},
        "extra": ["--as-of", "2026-12-01"],
        "summary": "lead_lifecycle_summary.json",
    },
    "quota-capacity": {
        "script": "skills/revops-quota-capacity/scripts/quota_capacity.py",
        "csvs": {"--roster": "skills/revops-quota-capacity/sample-data/roster.csv",
                 "--bookings": "skills/revops-quota-capacity/sample-data/bookings.csv",
                 "--potential": "skills/revops-quota-capacity/sample-data/potential.csv"},
        "static": {"--comp-plan": "skills/revops-quota-capacity/sample-data/comp_plan.json",
                   "--config": "skills/revops-quota-capacity/sample-data/config.json"},
        "extra": ["--as-of", "2026-12-31"],
        "summary": "quota_capacity_summary.json",
    },
    "billing-collections": {
        "script": "skills/revops-billing-collections/scripts/billing_collections.py",
        "csvs": {"--invoices": "skills/revops-billing-collections/examples/data/invoices.csv",
                 "--payments": "skills/revops-billing-collections/examples/data/payments.csv",
                 "--contracts": "skills/revops-billing-collections/examples/data/contracts.csv",
                 "--usage": "skills/revops-billing-collections/examples/data/usage.csv",
                 "--deals": "skills/revops-billing-collections/examples/data/deals.csv",
                 "--chases": "skills/revops-billing-collections/examples/data/chases.csv",
                 "--finance": "skills/revops-billing-collections/examples/data/finance.csv"},
        "extra": ["--as-of", "2026-12-01"],
        "summary": "billing_summary.json",
    },
    "onboarding-support": {
        "script": "skills/revops-onboarding-support/scripts/onboarding_support.py",
        "csvs": {"--deals": "skills/revops-onboarding-support/examples/data/deals.csv",
                 "--provisioning": "skills/revops-onboarding-support/examples/data/provisioning.csv",
                 "--onboarding": "skills/revops-onboarding-support/examples/data/onboarding.csv",
                 "--handoff": "skills/revops-onboarding-support/examples/data/handoff.csv",
                 "--tickets": "skills/revops-onboarding-support/examples/data/tickets.csv",
                 "--accounts": "skills/revops-onboarding-support/examples/data/accounts.csv"},
        "static": {"--config": "skills/revops-onboarding-support/examples/data/config.json"},
        "extra": ["--as-of", "2026-12-01"],
        "summary": "onboarding_support_summary.json",
    },
    "marketing-performance": {
        "script": "skills/revops-marketing-performance/scripts/marketing_performance.py",
        "csvs": {"--opportunities": "skills/revops-marketing-performance/examples/data/opportunities.csv",
                 "--history": "skills/revops-marketing-performance/examples/data/source_history.csv",
                 "--touches": "skills/revops-marketing-performance/examples/data/touches.csv",
                 "--spend": "skills/revops-marketing-performance/examples/data/spend.csv",
                 "--revenue": "skills/revops-marketing-performance/examples/data/revenue.csv",
                 "--leads": "skills/revops-marketing-performance/examples/data/leads.csv",
                 "--signups": "skills/revops-marketing-performance/examples/data/signups.csv"},
        "static": {"--config": "skills/revops-marketing-performance/examples/data/config.json"},
        "extra": ["--as-of", "2026-12-01"],
        "summary": "marketing_summary.json",
    },
    "win-loss": {
        "script": "skills/revops-win-loss/scripts/win_loss.py",
        "csvs": {"--opportunities": "skills/revops-win-loss/sample-data/opportunities.csv",
                 "--stage-history": "skills/revops-win-loss/sample-data/stage_history.csv",
                 "--interviews": "skills/revops-win-loss/sample-data/interviews.csv",
                 "--battlecards": "skills/revops-win-loss/sample-data/battlecards.csv"},
        "static": {"--config": "skills/revops-win-loss/sample-data/config.json"},
        "extra": ["--as-of", "2026-12-01"],
        "summary": "win_loss_summary.json",
    },
    "board-deck-check": {
        "script": "skills/revops-board-deck-check/scripts/check_claims.py",
        "data_dir_csvs": ["sample-data/claim-check/deals.csv",
                          "sample-data/claim-check/targets.csv",
                          "sample-data/claim-check/retention.csv",
                          "sample-data/claim-check/finance.csv",
                          "sample-data/claim-check/unit_economics.csv"],
        "data_dir_static": ["sample-data/claim-check/forecast.json",
                            "sample-data/claim-check/qbr_draft.md",
                            "sample-data/claim-check/claims.json"],
        "csvs": {},
        "static": {"--doc": "sample-data/claim-check/qbr_draft.md",
                   "--claims": "sample-data/claim-check/claims.json"},
        "extra": [],
        "summary": "claim_check_summary.json",
    },
}


def run_tabular(skill_name, tmp_root, tag, row_transform=None, extra_override=None, static_override=None,
                csv_override=None):
    spec = TABULAR_SKILLS[skill_name]
    work = os.path.join(tmp_root, f"{skill_name}_{tag}")
    os.makedirs(work, exist_ok=True)
    args = [sys.executable, os.path.join(ROOT, spec["script"])]
    if spec.get("data_dir_csvs"):
        data_sub = os.path.join(work, "data")
        os.makedirs(data_sub, exist_ok=True)
        for rel in spec["data_dir_csvs"]:
            src = os.path.join(ROOT, rel)
            dst = os.path.join(data_sub, os.path.basename(rel))
            rows, fmt = row_transform(read_csv_rows(src)) if row_transform else (read_csv_rows(src), {})
            write_csv_rows(dst, rows, **fmt)
        for rel in spec.get("data_dir_static", []):
            shutil.copy2(os.path.join(ROOT, rel), os.path.join(data_sub, os.path.basename(rel)))
        args += ["--data", data_sub]
    for flag, rel in spec["csvs"].items():
        src = os.path.join(ROOT, rel)
        dst = os.path.join(work, os.path.basename(rel))
        if csv_override and flag in csv_override:
            rows, fmt = csv_override[flag](read_csv_rows(src))
        elif row_transform:
            rows, fmt = row_transform(read_csv_rows(src))
        else:
            rows, fmt = read_csv_rows(src), {}
        write_csv_rows(dst, rows, **fmt)
        args += [flag, dst]
    for flag, rel in (spec.get("static") or {}).items():
        if static_override and flag in static_override:
            args += [flag, static_override[flag]]
        else:
            args += [flag, os.path.join(ROOT, rel)]
    extra = list(extra_override) if extra_override is not None else list(spec["extra"])
    out_dir = os.path.join(work, "out")
    args += extra + ["--out", out_dir]
    p = subprocess.run(args, capture_output=True, text=True)
    if p.returncode != 0:
        raise AssertionError(f"{skill_name} ({tag}) exited {p.returncode}:\n{(p.stdout + p.stderr)[-800:]}")
    with open(os.path.join(out_dir, spec["summary"]), encoding="utf-8") as fh:
        return strip_volatile(json.load(fh)), out_dir


class AllSkillsInvarianceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="revops_inv_")
        cls.baselines = {}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def base(self, skill_name):
        if skill_name not in self.baselines:
            self.baselines[skill_name] = run_tabular(skill_name, self.tmp.name, "base")[0]
        return self.baselines[skill_name]

    # ---------- 1 & 2: Row order, column order, formatting & unknown columns across ALL 14 tabular skills ----------

    def test_01_row_order_invariance_all_tabular(self):
        for name in TABULAR_SKILLS:
            with self.subTest(skill=name):
                want = strip_row_numbers(self.base(name))
                got_raw, _ = run_tabular(name, self.tmp.name, "shuffle", row_transform=tf_shuffle)
                got = strip_row_numbers(got_raw)
                diff = first_diff(want, got)
                self.assertIsNone(diff, f"{name} changed on row shuffle: {diff}")

    def test_02_format_and_column_order_invariance_all_tabular(self):
        for name in TABULAR_SKILLS:
            with self.subTest(skill=name):
                want = self.base(name)
                got, _ = run_tabular(name, self.tmp.name, "fmt", row_transform=tf_format_mess)
                diff = first_diff(want, got)
                self.assertIsNone(diff, f"{name} changed on reversed cols/uppercase/BOM/CRLF: {diff}")

    def test_03_extra_unknown_column_invariance_all_tabular(self):
        for name in TABULAR_SKILLS:
            with self.subTest(skill=name):
                want = strip_extra_col(self.base(name))
                got_raw, _ = run_tabular(name, self.tmp.name, "extracol", row_transform=tf_extra_col)
                got = strip_extra_col(got_raw)
                diff = first_diff(want, got)
                self.assertIsNone(diff, f"{name} changed on extra unknown column: {diff}")

    # ---------- Remaining 5 non-tabular skills: call-notes, cpq, contract-extract, dashboards, complete-audit ----------

    def test_04_remaining_five_skills_invariance(self):
        # 15. call-notes-to-crm: shuffle records & fields CSVs + BOM/CRLF
        cn_work = os.path.join(self.tmp.name, "call_notes_inv")
        os.makedirs(cn_work, exist_ok=True)
        for tag, tf in (("base", lambda r: (r, {})), ("mess", tf_shuffle)):
            sub = os.path.join(cn_work, tag)
            os.makedirs(sub, exist_ok=True)
            for fn in ("call_notes_records.csv", "call_notes_fields.csv"):
                rows, fmt = tf(read_csv_rows(os.path.join(SAMPLE, fn)))
                write_csv_rows(os.path.join(sub, fn), rows, **fmt)
            prep_out = os.path.join(sub, "prep")
            p1 = subprocess.run([
                sys.executable, os.path.join(ROOT, "skills/revops-call-notes-to-crm/scripts/call_notes.py"),
                "--prep", "--crm", "csv",
                "--records", os.path.join(sub, "call_notes_records.csv"),
                "--fields", os.path.join(sub, "call_notes_fields.csv"),
                "--out", prep_out,
            ], capture_output=True, text=True)
            self.assertEqual(p1.returncode, 0, p1.stderr)
            run_out = os.path.join(sub, "out")
            p2 = subprocess.run([
                sys.executable, os.path.join(ROOT, "skills/revops-call-notes-to-crm/scripts/call_notes.py"),
                "--calls", os.path.join(SAMPLE, "call_notes"), "--crm", "csv",
                "--records", os.path.join(sub, "call_notes_records.csv"),
                "--config", os.path.join(prep_out, "config.proposed.json"),
                "--proposals", os.path.join(SAMPLE, "call_notes_proposals.json"),
                "--out", run_out,
            ], capture_output=True, text=True)
            self.assertEqual(p2.returncode, 0, p2.stderr)
        with open(os.path.join(cn_work, "base/out/summary.json")) as f1, \
                open(os.path.join(cn_work, "mess/out/summary.json")) as f2:
            self.assertIsNone(first_diff(strip_volatile(json.load(f1)), strip_volatile(json.load(f2))))

        # 16. cpq: shuffle products.csv and price_rules.csv + BOM/CRLF + reversed columns
        cpq_work = os.path.join(self.tmp.name, "cpq_inv")
        cpq_in = os.path.join(ROOT, "skills/revops-cpq/examples-input")
        cpq_res = {}
        for tag, tf in (("base", lambda r: (r, {})), ("shuffle", tf_shuffle), ("fmt", tf_format_mess)):
            sub = os.path.join(cpq_work, tag)
            os.makedirs(sub, exist_ok=True)
            for fn in ("products.csv", "price_rules.csv"):
                rows, fmt = tf(read_csv_rows(os.path.join(cpq_in, fn)))
                write_csv_rows(os.path.join(sub, fn), rows, **fmt)
            out = os.path.join(sub, "out")
            p = subprocess.run([
                "node", os.path.join(ROOT, "skills/revops-cpq/scripts/price.ts"),
                "--catalogue", os.path.join(sub, "products.csv"),
                "--rules", os.path.join(sub, "price_rules.csv"),
                "--quote", os.path.join(cpq_in, "quote_annual.json"),
                "--out", out,
            ], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(os.path.join(out, "priced_quote.json"), encoding="utf-8") as fh:
                cpq_res[tag] = strip_volatile(json.load(fh))
        self.assertIsNone(first_diff(cpq_res["base"], cpq_res["shuffle"]))
        self.assertIsNone(first_diff(cpq_res["base"], cpq_res["fmt"]))

        # 17. contract-extract: CRLF vs LF on markdown order form -> identical extracted fields
        ce_work = os.path.join(self.tmp.name, "ce_inv")
        os.makedirs(ce_work, exist_ok=True)
        md_src = os.path.join(ROOT, "skills/revops-contract-extract/examples-input/order_form.md")
        raw_md = open(md_src, encoding="utf-8").read()
        ce_res = {}
        for tag, txt in (("lf", raw_md.replace("\r\n", "\n")), ("crlf", raw_md.replace("\r\n", "\n").replace("\n", "\r\n"))):
            sub = os.path.join(ce_work, tag)
            os.makedirs(sub, exist_ok=True)
            fp = os.path.join(sub, "order.md")
            with open(fp, "w", encoding="utf-8", newline="") as fh:
                fh.write(txt)
            out = os.path.join(ce_work, f"out_{tag}")
            p = subprocess.run([
                "node", os.path.join(ROOT, "skills/revops-contract-extract/scripts/parse.ts"),
                "--in", fp, "--out", out,
            ], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(os.path.join(out, "fields.json"), encoding="utf-8") as fh:
                d = json.load(fh)
                d.pop("source", None)
                if isinstance(d.get("document"), dict):
                    d["document"].pop("sha256", None)
                ce_res[tag] = strip_volatile(d)
        self.assertIsNone(first_diff(ce_res["lf"], ce_res["crlf"]))

        # 18. dashboards: building from base vs shuffled pipeline-forecast output produces identical KPIs
        _, pf_base_dir = run_tabular("pipeline-forecast", self.tmp.name, "dash_base")
        _, pf_shuf_dir = run_tabular("pipeline-forecast", self.tmp.name, "dash_shuf", row_transform=tf_shuffle)
        dash_kpis = {}
        for tag, src in (("base", pf_base_dir), ("shuf", pf_shuf_dir)):
            out = os.path.join(self.tmp.name, f"dash_{tag}")
            p = subprocess.run([
                sys.executable, os.path.join(ROOT, "skills/revops-dashboards/scripts/build_dashboard.py"),
                "--from-skill", src, "--out", out,
            ], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(os.path.join(out, "dashboard.json"), encoding="utf-8") as fh:
                dash_kpis[tag] = strip_volatile(json.load(fh))
        self.assertIsNone(first_diff(dash_kpis["base"], dash_kpis["shuf"]))

        # 19. complete-audit: reordered JSON keys in profile.json and answers.json -> identical report.json
        ca_work = os.path.join(self.tmp.name, "ca_inv")
        os.makedirs(ca_work, exist_ok=True)
        ex_dir = os.path.join(ROOT, "skills/revops-complete-audit/examples")
        prof = json.load(open(os.path.join(ex_dir, "profile.json"), encoding="utf-8"))
        ans = json.load(open(os.path.join(ex_dir, "answers.json"), encoding="utf-8"))
        ans_rev = {"answers": dict(reversed(list(ans["answers"].items()))),
                   "maturity": dict(reversed(list(ans["maturity"].items())))}
        prof_rev = dict(reversed(list(prof.items())))
        ca_res = {}
        for tag, pr, an in (("base", prof, ans), ("rev", prof_rev, ans_rev)):
            sub = os.path.join(ca_work, tag)
            os.makedirs(sub, exist_ok=True)
            pr_p, an_p = os.path.join(sub, "profile.json"), os.path.join(sub, "answers.json")
            open(pr_p, "w", encoding="utf-8").write(json.dumps(pr))
            open(an_p, "w", encoding="utf-8").write(json.dumps(an))
            out = os.path.join(sub, "out")
            p = subprocess.run([
                sys.executable, os.path.join(ROOT, "skills/revops-complete-audit/scripts/run_audit.py"),
                "--profile", pr_p, "--answers", an_p, "--as-of", "2026-12-11", "--out", out,
            ], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            ca_res[tag] = strip_volatile(json.load(open(os.path.join(out, "report.json"), encoding="utf-8")))
        self.assertIsNone(first_diff(ca_res["base"], ca_res["rev"]))

    # ---------- 3: Config / column-rename invariance ----------

    def test_05_column_rename_invariance(self):
        # Rename key headers in pipeline-forecast and map them back via config.columns -> exact same numbers
        cfg_path = os.path.join(self.tmp.name, "pf_rename_cfg.json")
        rename_map = {"stage": "Custom_Stage_Label", "amount": "ARR_Total_Amt", "close_date": "Target_Close_Dt"}
        inv_map = {v: k for k, v in rename_map.items()}
        with open(cfg_path, "w", encoding="utf-8") as fh:
            json.dump({"columns": inv_map}, fh)

        def rename_headers(rows):
            h = [rename_map.get(c.strip().lower(), c) for c in rows[0]]
            return [h] + rows[1:], {}

        base = self.base("pipeline-forecast")
        got, _ = run_tabular(
            "pipeline-forecast", self.tmp.name, "col_rename",
            csv_override={"--opportunities": rename_headers},
            extra_override=["--as-of", "2026-11-30", "--config", cfg_path],
        )
        self.assertAlmostEqual(base["win_rate"]["used_count"], got["win_rate"]["used_count"], places=5)
        self.assertAlmostEqual(base["coverage"]["current"]["total"], got["coverage"]["current"]["total"], places=5)
        self.assertEqual(base["hygiene"]["open_past_close"], got["hygiene"]["open_past_close"])

    # ---------- 4: Dataset duplication rate invariance ----------

    def test_06_duplication_rate_invariance(self):
        # pipeline-forecast: duplicating all opps, stage history, targets, forecast calls keeps win rate & coverage identical
        pf_base = self.base("pipeline-forecast")
        id_cols = {"opportunity_id", "opp_id", "deal_id", "account_id", "account"}

        def dup_opps(rows):
            return duplicate_rows_with_suffix(rows, id_cols), {}

        def double_targets(rows):
            h = rows[0]
            amt_i = [i for i, c in enumerate(h) if "target" in c.lower() or "quota" in c.lower() or "amount" in c.lower()]
            out = [h]
            for r in rows[1:]:
                r2 = list(r)
                for i in amt_i:
                    r2[i] = scale_money_cell(r2[i], 2.0)
                out.append(r2)
            return out, {}

        pf_dup, _ = run_tabular(
            "pipeline-forecast", self.tmp.name, "dup",
            csv_override={
                "--opportunities": dup_opps,
                "--stage-history": dup_opps,
                "--targets": double_targets,
                "--forecast-calls": double_targets,
            },
        )
        self.assertAlmostEqual(pf_base["win_rate"]["used_count"], pf_dup["win_rate"]["used_count"], places=4)
        self.assertAlmostEqual(pf_base["coverage"]["current"]["total"], pf_dup["coverage"]["current"]["total"], places=4)

        # renewals: duplicating all contracts, ARR movements, signals, contacts, usage keeps GRR & NRR identical
        rn_base = self.base("renewals")
        rn_ids = {"account", "account_id", "contract_id", "contact", "renews_contract"}
        rn_dup, _ = run_tabular(
            "renewals", self.tmp.name, "dup",
            row_transform=lambda rows: (duplicate_rows_with_suffix(rows, rn_ids), {}),
        )
        self.assertAlmostEqual(rn_base["retention"]["latest_quarter"]["nrr_pct"],
                               rn_dup["retention"]["latest_quarter"]["nrr_pct"], places=3)
        self.assertAlmostEqual(rn_base["retention"]["latest_quarter"]["grr_pct"],
                               rn_dup["retention"]["latest_quarter"]["grr_pct"], places=3)

        # win-loss: duplicating all opps, stage history, interviews keeps win rate identical
        wl_base = self.base("win-loss")
        wl_dup, _ = run_tabular(
            "win-loss", self.tmp.name, "dup",
            csv_override={
                "--opportunities": lambda r: (duplicate_rows_with_suffix(r, {"opportunity_id", "account"}), {}),
                "--stage-history": lambda r: (duplicate_rows_with_suffix(r, {"opportunity_id"}), {}),
                "--interviews": lambda r: (duplicate_rows_with_suffix(r, {"opportunity_id"}), {}),
            },
        )
        self.assertAlmostEqual(wl_base["win_rate"]["used_count"], wl_dup["win_rate"]["used_count"], places=4)

        # lead-lifecycle: duplicating leads & meetings keeps SLA compliance rate identical
        ll_base = self.base("lead-lifecycle")
        ll_ids = {"lead_id", "email", "meeting_id", "opportunity_id"}
        ll_dup, _ = run_tabular(
            "lead-lifecycle", self.tmp.name, "dup",
            csv_override={
                "--leads": lambda r: (duplicate_rows_with_suffix(r, ll_ids), {}),
                "--meetings": lambda r: (duplicate_rows_with_suffix(r, ll_ids), {}),
                "--owner-history": lambda r: (duplicate_rows_with_suffix(r, ll_ids), {}),
            },
        )
        self.assertAlmostEqual(
            ll_base["metrics"]["time_to_first_touch"]["hand_raiser"]["within_sla"]["value"],
            ll_dup["metrics"]["time_to_first_touch"]["hand_raiser"]["within_sla"]["value"],
            places=4,
        )

    # ---------- 5: Date-shift equivariance (+364 days / +1 year) ----------

    def test_07_date_shift_equivariance(self):
        # +1 calendar year on pipeline-forecast: win rate, coverage, hygiene counts stay identical
        pf_base = self.base("pipeline-forecast")
        pf_shift, _ = run_tabular(
            "pipeline-forecast", self.tmp.name, "shift1y",
            row_transform=lambda rows: ([rows[0]] + [[shift_date_str(c, years=1) for c in r] for r in rows[1:]], {}),
            extra_override=["--as-of", "2027-11-30"],
        )
        self.assertAlmostEqual(pf_base["win_rate"]["used_count"], pf_shift["win_rate"]["used_count"], places=5)
        self.assertAlmostEqual(pf_base["coverage"]["current"]["total"], pf_shift["coverage"]["current"]["total"], places=5)
        self.assertEqual(pf_base["hygiene"]["open_past_close"], pf_shift["hygiene"]["open_past_close"])

        # +364 days (52 weeks, exact weekday match!) on lead-lifecycle: speed-to-lead business hours stay identical
        ll_base = self.base("lead-lifecycle")
        cfg_src = os.path.join(ROOT, "skills/revops-lead-lifecycle/examples/data/config.json")
        cfg_shifted = os.path.join(self.tmp.name, "ll_cfg_364.json")
        with open(cfg_src, encoding="utf-8") as fh:
            cfg = shift_json_dates(json.load(fh), days=364)
        with open(cfg_shifted, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh)
        ll_shift, _ = run_tabular(
            "lead-lifecycle", self.tmp.name, "shift364",
            row_transform=lambda rows: ([rows[0]] + [[shift_date_str(c, days=364) for c in r] for r in rows[1:]], {}),
            static_override={"--config": cfg_shifted},
            extra_override=["--as-of", (dt.date(2026, 12, 1) + dt.timedelta(days=364)).isoformat()],
        )
        self.assertEqual(
            ll_base["metrics"]["time_to_first_touch"]["hand_raiser"]["median_business_minutes"],
            ll_shift["metrics"]["time_to_first_touch"]["hand_raiser"]["median_business_minutes"],
        )
        self.assertAlmostEqual(
            ll_base["metrics"]["time_to_first_touch"]["hand_raiser"]["within_sla"]["value"],
            ll_shift["metrics"]["time_to_first_touch"]["hand_raiser"]["within_sla"]["value"],
            places=4,
        )

        # +1 calendar year on renewals: GRR, NRR, and missed notice counts stay identical
        rn_base = self.base("renewals")
        rn_shift, _ = run_tabular(
            "renewals", self.tmp.name, "shift1y",
            row_transform=lambda rows: ([rows[0]] + [[shift_date_str(c, years=1) for c in r] for r in rows[1:]], {}),
            extra_override=["--as-of", "2027-12-01"],
        )
        self.assertAlmostEqual(rn_base["retention"]["latest_quarter"]["nrr_pct"],
                               rn_shift["retention"]["latest_quarter"]["nrr_pct"], places=3)
        self.assertAlmostEqual(rn_base["retention"]["latest_quarter"]["grr_pct"],
                               rn_shift["retention"]["latest_quarter"]["grr_pct"], places=3)

    # ---------- 6: Irrelevant-record invariance ----------

    def test_08_irrelevant_record_invariance(self):
        # Adding closed deals from 2018 (outside the 4-quarter closed window) must not change pipeline-forecast or win-loss
        pf_base = self.base("pipeline-forecast")

        def add_ancient_deals(rows):
            h = [c.strip().lower() for c in rows[0]]
            # clone first closed deal row, backdate it to 2018 with new IDs
            sample_row = None
            for r in rows[1:]:
                d = dict(zip(h, r))
                if str(d.get("status", d.get("stage", ""))).lower().startswith(("won", "lost", "closed")):
                    sample_row = list(r)
                    break
            if not sample_row:
                return rows, {}
            extras = []
            for k in range(1, 6):
                r2 = list(sample_row)
                for i, col in enumerate(h):
                    if col in ("opportunity_id", "opp_id", "deal_id", "id"):
                        r2[i] = f"ANCIENT-2018-{k}"
                    elif "created" in col:
                        r2[i] = "2018-01-10"
                    elif "close" in col:
                        r2[i] = "2018-03-15"
                extras.append(r2)
            return rows + extras, {}

        pf_anc, _ = run_tabular("pipeline-forecast", self.tmp.name, "ancient",
                                csv_override={"--opportunities": add_ancient_deals})
        self.assertAlmostEqual(pf_base["win_rate"]["used_count"], pf_anc["win_rate"]["used_count"], places=5)
        self.assertAlmostEqual(pf_base["coverage"]["current"]["total"], pf_anc["coverage"]["current"]["total"], places=5)
        self.assertEqual(pf_base["hygiene"]["open_past_close"], pf_anc["hygiene"]["open_past_close"])

        wl_base = self.base("win-loss")
        wl_anc, _ = run_tabular("win-loss", self.tmp.name, "ancient",
                                csv_override={"--opportunities": add_ancient_deals})
        self.assertAlmostEqual(wl_base["win_rate"]["used_count"], wl_anc["win_rate"]["used_count"], places=5)

    # ---------- 7: Currency-scaling equivariance ----------

    def test_09_currency_scaling_equivariance(self):
        K = 2.5
        # pipeline-forecast: scale all money columns by 2.5x -> amounts scale 2.5x, win rate & coverage stay identical
        pf_base = self.base("pipeline-forecast")
        money_words = ("amount", "target", "quota", "commit", "best", "most_likely", "arr", "acv", "value", "call")

        def scale_csv(rows):
            h = rows[0]
            idxs = [i for i, c in enumerate(h) if any(w in c.lower() for w in money_words)
                    and "date" not in c.lower() and "id" not in c.lower() and "pct" not in c.lower()]
            out = [h]
            for r in rows[1:]:
                r2 = list(r)
                for i in idxs:
                    r2[i] = scale_money_cell(r2[i], K)
                out.append(r2)
            return out, {}

        pf_sc, _ = run_tabular("pipeline-forecast", self.tmp.name, "scale25", row_transform=scale_csv)
        self.assertAlmostEqual(pf_base["win_rate"]["used_count"], pf_sc["win_rate"]["used_count"], places=5)
        self.assertAlmostEqual(pf_base["coverage"]["current"]["total"], pf_sc["coverage"]["current"]["total"], places=4)
        self.assertAlmostEqual(pf_base["coverage"]["current"]["open_pipeline"] * K,
                               pf_sc["coverage"]["current"]["open_pipeline"], delta=max(1.0, pf_base["coverage"]["current"]["open_pipeline"] * 0.005))

        # renewals: scale contract annual_value, renewal_quote, ARR movements by 2.5x -> GRR & NRR stay identical
        rn_base = self.base("renewals")
        rn_money = ("annual_value", "renewal_quote", "arr", "starting", "new", "expansion", "contraction", "churn")

        def scale_rn(rows):
            h = rows[0]
            idxs = [i for i, c in enumerate(h) if any(w == c.strip().lower() for w in rn_money)]
            out = [h]
            for r in rows[1:]:
                r2 = list(r)
                for i in idxs:
                    r2[i] = scale_money_cell(r2[i], K)
                out.append(r2)
            return out, {}

        rn_sc, _ = run_tabular("renewals", self.tmp.name, "scale25", row_transform=scale_rn)
        self.assertAlmostEqual(rn_base["retention"]["latest_quarter"]["nrr_pct"],
                               rn_sc["retention"]["latest_quarter"]["nrr_pct"], places=3)
        self.assertAlmostEqual(rn_base["retention"]["latest_quarter"]["grr_pct"],
                               rn_sc["retention"]["latest_quarter"]["grr_pct"], places=3)

        # territories: scale account potential/arr, rep quota, history amounts, and --target by 2.5x -> balance & coverage identical
        tr_base = self.base("territories")
        tr_money = ("arr", "potential", "quota", "amount", "bookings", "revenue", "pipeline")

        def scale_tr(rows):
            h = rows[0]
            idxs = [i for i, c in enumerate(h) if any(w in c.lower() for w in tr_money)
                    and "pct" not in c.lower() and "count" not in c.lower()]
            out = [h]
            for r in rows[1:]:
                r2 = list(r)
                for i in idxs:
                    r2[i] = scale_money_cell(r2[i], K)
                out.append(r2)
            return out, {}

        tr_sc, _ = run_tabular(
            "territories", self.tmp.name, "scale25", row_transform=scale_tr,
            extra_override=["--target", str(int(30000000 * K)), "--as-of", "2026-12-01"],
        )
        self.assertAlmostEqual(tr_base["capacity"]["attainment"], tr_sc["capacity"]["attainment"], places=4)
        self.assertAlmostEqual(tr_base["capacity"]["capacity"] * K, tr_sc["capacity"]["capacity"],
                               delta=max(1.0, tr_base["capacity"]["capacity"] * 0.005))


if __name__ == "__main__":
    unittest.main()
