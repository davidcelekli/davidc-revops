#!/usr/bin/env python3
"""Write exports for 25 unusual companies and run nine skill commands on each.

The companies in roster.json are the shapes the main benchmark has few of: business models outside SaaS, regulated
buyers, extreme sizes (five deals, one rep, nothing won, nothing lost, 6,000 deals in six currencies) and messy CRM
exports (Salesforce, HubSpot, Dynamics and Close layouts, day-first dates, cp1252, renamed columns, German stage
names). Everything is invented and seeded, so every run writes the same files.

What it checks:
  - every command exits 0 with no traceback, and its JSON has no NaN or Infinity
  - the forecast, win-loss and stage-conversion skills count the deals the generator wrote: won and lost in the
    skill's own window, and open
  - where a company has one currency, the forecast's open pipeline for the quarter is the amount the generator wrote
  - a company with five deals, no wins or no losses gets its win rate marked as a small sample
What it doesn't check: findings, wording, and the figures of the other six commands. The main benchmark's answer
keys do that for its own companies.

Usage:
    python3 bench/outliers/run_outliers.py --work /tmp/revops-outliers [--slugs a,b] [--jobs 4]
"""

import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
REPO = os.path.dirname(BENCH)
SKILLS = os.path.join(REPO, "skills")
AS_OF = dt.date(2026, 11, 30)
TIMEOUT_S = 300
TRACEBACK_RE = re.compile(r"Traceback \(most recent call last\)|^\s+at .+:\d+:\d+\)?\s*$", re.M)

CUR_SIGN = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "KRW": "₩", "CHF": "CHF ", "BRL": "R$"}
FX_FROM_USD = {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "JPY": 150.0, "KRW": 1370.0, "CHF": 0.88, "BRL": 5.2}


def rng_for(slug, salt):
    h = hashlib.sha256(f"outlier-v1:{slug}:{salt}".encode()).hexdigest()
    return random.Random(int(h[:16], 16))


def fmt_date(d, quirks):
    if "us_mmddyyyy_dates" in quirks:
        return d.strftime("%m/%d/%Y")
    if "eu_ddmmyyyy_dates" in quirks:
        return d.strftime("%d/%m/%Y")
    return d.isoformat()


def fmt_amt(val, cur, quirks):
    v = round(val * FX_FROM_USD.get(cur, 1.0), 2)
    if "accounting_negatives" in quirks and v < 0:
        return f"({abs(v):,.2f})"
    sign = CUR_SIGN.get(cur, f"{cur} ")
    if cur in ("JPY", "KRW"):
        return f"{sign}{int(round(v)):,}"
    return f"{sign}{v:,.2f}"


def write_csv(path, headers, rows, quirks=()):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    enc = "cp1252" if "cp1252" in quirks else ("utf-8-sig" if "bom_crlf" in quirks else "utf-8")
    lt = "\r\n" if "bom_crlf" in quirks else "\n"
    with open(path, "w", newline="", encoding=enc, errors="replace") as fh:
        w = csv.writer(fh, lineterminator=lt)
        w.writerow(headers)
        w.writerows(rows)


def generate_company(co, out_root):
    """Generate consistent multi-skill exports and expected outlier checks for one company."""
    slug = co["slug"]
    quirks = set(co.get("quirks", []))
    rng = rng_for(slug, "world")
    cdir = os.path.join(out_root, "data", slug)
    os.makedirs(cdir, exist_ok=True)

    currencies = co["currencies"]
    n_reps = co["reps"]
    n_deals = co["deals"]
    fy = co["fy_start_month"]

    # Reps
    first_names = ["Maren", "Toby", "Kiran", "Soren", "Nadia", "Hector", "Yuki", "Bram", "Lina", "Darius"]
    last_names = ["Veld", "Koster", "Bhat", "Lindholm", "Okafor", "Ramos", "Sato", "De Vries", "Moreau", "Kowalski"]
    if "accented_names" in quirks or "cp1252" in quirks:
        first_names = ["René", "Søren", "Chloé", "Jürgen", "Inés", "Måns", "Łukasz", "Frédéric", "Noëlle", "Björn"]
    reps = []
    for i in range(n_reps):
        rid = f"REP-{i+1:03d}"
        name = f"{first_names[i % len(first_names)]} {last_names[(i * 3) % len(last_names)]}"
        if i >= len(first_names):
            name += f" {i+1}"
        hire = AS_OF - dt.timedelta(days=rng.randint(450, 1200))
        quota = 1200000 if co["size"] in ("large", "mega") else (600000 if co["size"] == "mid" else 300000)
        reps.append({"id": rid, "name": name, "hire_date": hire, "quota": quota,
                     "ote": round(quota / 4.5, 2), "segment": ["SMB", "Mid-Market", "Enterprise"][i % 3],
                     "active": "true"})

    # Accounts
    n_accts = max(3, min(400, max(n_deals // 2, 12)))
    if "five_deals_only" in quirks:
        n_accts = 5
    industries = ["Healthcare", "Manufacturing", "FinServ", "Education", "Government", "Logistics", "SaaS"]
    accts = []
    for i in range(n_accts):
        aid = f"0015G0000{i:06d}" if "sf_15char_ids" in quirks else f"ACC-{i+1:04d}"
        nm = f"Veltor {co['industry'].split()[0]} {i+1}"
        accts.append({
            "id": aid, "name": nm, "domain": f"acct{i+1}.{slug}.example",
            "industry": industries[i % len(industries)],
            "employees": rng.choice([25, 120, 450, 2500, 12000]),
            "owner": reps[i % n_reps]["name"],
            "arr": rng.randint(15000, 250000),
            "segment": reps[i % n_reps]["segment"],
            "country": rng.choice(["US", "DE", "GB", "JP", "CH"]),
        })

    # Stage & picklist vocabulary (supports non-English & half-migrated CRMs)
    if "non_english_picklists" in quirks:
        open_stages = ["Entdeckung", "Qualifiziert", "Angebot", "Verhandlung"]
        won_stage, lost_stage = "Gewonnen", "Verloren"
        loss_reasons = ["Preis", "Keine Entscheidung", "Wettbewerb", "Kein Budget", "Fehlende Funktion"]
    elif "half_migrated_stages" in quirks:
        open_stages = ["S1 - Qualify", "S2 - Demo", "Proposal", "Negotiation"]
        won_stage, lost_stage = "Closed Won", "Closed Lost"
        loss_reasons = ["Price", "No decision", "Competitor", "Timing", "Missing feature"]
    else:
        open_stages = ["Discovery", "Qualified", "Proposal", "Negotiation"]
        won_stage, lost_stage = "Closed Won", "Closed Lost"
        loss_reasons = ["Price", "No decision", "Competitor", "No budget", "Missing feature"]

    # Opportunities + Stage History
    opps = []
    stage_hist = []
    start_window = AS_OF - dt.timedelta(days=480)
    # Plant guaranteed issues for non-extreme companies
    for i in range(n_deals):
        oid = f"0065G0000{i:06d}" if "sf_15char_ids" in quirks else f"OPP-{i+1:05d}"
        acct = accts[i % n_accts]
        rep = reps[i % n_reps]
        cur = currencies[i % len(currencies)]
        base_amt = rng.randint(12000, 180000)
        if co["model"] == "regulated_healthcare":
            cycle = rng.randint(240, 520)
        elif co["model"] == "public_sector":
            cycle = rng.randint(180, 400)
        elif co["model"] == "ai_token_usage":
            cycle = rng.randint(14, 55)
        else:
            cycle = rng.randint(25, 110)

        # Status distribution
        if "zero_lost_deals" in quirks:
            status = "won" if i < int(n_deals * 0.75) else "open"
        elif "zero_won_deals" in quirks:
            status = "lost" if i < int(n_deals * 0.65) else "open"
        elif "five_deals_only" in quirks:
            status = ["won", "won", "lost", "open", "open"][i]
        else:
            r = rng.random()
            status = "won" if r < 0.30 else ("lost" if r < 0.72 else "open")

        if "single_quarter_closes" in quirks and status != "open":
            # Force all closed deals into Q4 (Nov-Jan for Feb FY, or Aug-Oct for Nov)
            close_d = dt.date(2026, 9, 1) + dt.timedelta(days=rng.randint(0, 75))
            created_d = close_d - dt.timedelta(days=cycle)
        elif status == "open":
            created_d = AS_OF - dt.timedelta(days=rng.randint(15, 140))
            # Plant 2 past-close open deals when n_deals >= 10
            if i < 2 and n_deals >= 10:
                close_d = AS_OF - dt.timedelta(days=rng.randint(15, 45))
            else:
                close_d = AS_OF + dt.timedelta(days=rng.randint(5, 75))
        else:
            close_d = start_window + dt.timedelta(days=rng.randint(30, 460))
            if close_d > AS_OF:
                close_d = AS_OF - dt.timedelta(days=rng.randint(1, 30))
            created_d = close_d - dt.timedelta(days=cycle)

        stage = won_stage if status == "won" else (lost_stage if status == "lost" else open_stages[i % len(open_stages)])
        lr = loss_reasons[i % len(loss_reasons)] if status == "lost" else ""
        fc = "Closed" if status != "open" else ("Commit" if stage == open_stages[-1] else ("Best Case" if stage == open_stages[-2] else "Pipeline"))
        next_step = "" if (status == "open" and i == 3 and n_deals >= 10) else "Executive alignment call"
        deal_type = "New Business" if i % 4 else "Expansion"
        if "hs_semicolon_multiselect" in quirks:
            competitor = "Fernbrook;Vantleigh" if i % 3 == 0 else ""
        else:
            competitor = "Fernbrook" if i % 3 == 0 else ""

        opps.append({
            "opportunity_id": oid, "account_id": acct["id"], "account": acct["name"],
            "owner": rep["name"], "segment": rep["segment"], "type": deal_type,
            "stage": stage, "status": status, "forecast_category": fc,
            "amount": base_amt, "currency": cur,
            "created_date": created_d, "close_date": close_d,
            "loss_reason": lr, "competitor": competitor, "next_step": next_step,
            "push_count": 4 if (status == "open" and i == 4 and n_deals >= 10) else rng.choice([0, 0, 1]),
        })
        # Stage history entries
        n_steps = len(open_stages) if status != "open" else (open_stages.index(stage) + 1)
        span = max(1, (min(close_d, AS_OF) - created_d).days)
        for st_i in range(n_steps):
            ed = created_d + dt.timedelta(days=int(span * st_i / max(1, n_steps)))
            stage_hist.append((oid, open_stages[st_i], fmt_date(ed, quirks)))
        if status != "open":
            stage_hist.append((oid, stage, fmt_date(close_d, quirks)))

    truth = [{"status": o["status"], "close": o["close_date"].isoformat(), "currency": o["currency"],
              "amount": round(o["amount"] * FX_FROM_USD.get(o["currency"], 1.0), 2)} for o in opps]
    with open(os.path.join(cdir, "truth.json"), "w", encoding="utf-8") as fh:
        json.dump({"quirks": sorted(quirks), "deals": truth}, fh)

    # Write Pipeline-Forecast & Win-Loss & Stage-Conversion inputs
    pf_dir = os.path.join(cdir, "pipeline-forecast")
    os.makedirs(pf_dir, exist_ok=True)

    # Header mapping for messy CRM exports; the skills know HubSpot's and Close's own column names
    if "renamed_headers_config" in quirks:
        opp_headers = ["OppRef", "AcctRef", "ClientName", "RepName", "Seg", "DealKind", "PhaseName", "DealState",
                       "ForecastTier", "DealVal", "IsoCur", "OpenDt", "TargetCloseDt", "LostBecause", "Rival",
                       "NextAction", "PushNum"]
        pf_col_cfg = {"OppRef": "id", "ClientName": "account", "RepName": "owner", "Seg": "segment",
                      "DealKind": "type", "PhaseName": "stage", "DealState": "status",
                      "ForecastTier": "forecast_category", "DealVal": "amount", "IsoCur": "currency",
                      "OpenDt": "created", "TargetCloseDt": "close_date", "LostBecause": "loss_reason",
                      "Rival": "competitor", "NextAction": "next_step", "PushNum": "push_count"}
        wl_col_cfg = {"OppRef": "id", "ClientName": "account", "RepName": "owner", "Seg": "segment",
                      "DealKind": "type", "PhaseName": "stage", "DealState": "status",
                      "DealVal": "amount", "IsoCur": "currency", "OpenDt": "created",
                      "TargetCloseDt": "close_date", "LostBecause": "loss_reason", "Rival": "competitor"}
        sc_col_cfg = {"OppRef": "id", "ClientName": "account", "RepName": "owner", "Seg": "segment",
                      "DealKind": "type", "PhaseName": "stage", "DealState": "status",
                      "DealVal": "amount", "OpenDt": "created", "TargetCloseDt": "close",
                      "LostBecause": "loss_reason"}
        da_col_cfg = {"OppRef": "id", "AcctRef": "account_id", "ClientName": "name", "RepName": "owner",
                      "PhaseName": "stage", "DealState": "status", "DealVal": "amount",
                      "OpenDt": "created_date", "TargetCloseDt": "close_date", "LostBecause": "loss_reason",
                      "NextAction": "next_step", "PushNum": "push_count"}
    elif "close_headers_config" in quirks:
        opp_headers = ["id", "lead_id", "lead_name", "user_name", "status_label", "status_type", "value",
                       "value_currency", "value_formatted", "value_period", "date_created", "date_won", "date_lost"]
        pf_col_cfg = wl_col_cfg = sc_col_cfg = da_col_cfg = {}
    elif "hs_headers" in quirks:
        opp_headers = ["hs_object_id", "associated_company_id", "dealname", "hubspot_owner_id", "segment", "dealtype",
                       "dealstage", "status", "hs_forecast_category", "amount", "deal_currency_code", "createdate",
                       "closedate", "closed_lost_reason", "competitor", "hs_next_step", "push_count"]
        pf_col_cfg = wl_col_cfg = sc_col_cfg = da_col_cfg = {}
    else:
        opp_headers = ["opportunity_id", "account_id", "account", "owner", "segment", "type", "stage", "status",
                       "forecast_category", "amount", "currency", "created_date", "close_date",
                       "loss_reason", "competitor", "next_step", "push_count"]
        pf_col_cfg = wl_col_cfg = sc_col_cfg = da_col_cfg = {}

    opp_rows = []
    for o in opps:
        if "close_headers_config" in quirks:   # Close's own layout: cents, UTC timestamps, date_lost apart from date_won
            lost = o["status"] == "lost"
            opp_rows.append([
                o["opportunity_id"], o["account_id"], o["account"], o["owner"], o["stage"],
                "active" if o["status"] == "open" else o["status"], o["amount"] * 100, o["currency"],
                f"${o['amount']:,}", "one_time", f"{o['created_date']} 15:53:52.829000+00:00",
                o["created_date"] + dt.timedelta(days=30) if lost else o["close_date"],   # expected, not when it was lost
                f"{o['close_date']} 09:12:01.114000+00:00" if lost else "",
            ])
            continue
        opp_rows.append([
            o["opportunity_id"], o["account_id"], o["account"], o["owner"], o["segment"], o["type"],
            o["stage"], o["status"], o["forecast_category"],
            fmt_amt(o["amount"], o["currency"], quirks), o["currency"],
            fmt_date(o["created_date"], quirks), fmt_date(o["close_date"], quirks),
            o["loss_reason"], o["competitor"], o["next_step"], o["push_count"],
        ])
    write_csv(os.path.join(pf_dir, "opportunities.csv"), opp_headers, opp_rows, quirks)
    write_csv(os.path.join(pf_dir, "stage_history.csv"), ["opportunity_id", "stage", "entered_date"], stage_hist, quirks)

    # Targets
    q_target = sum(r["quota"] for r in reps) / 4.0
    write_csv(os.path.join(pf_dir, "targets.csv"),
              ["period", "owner", "target"],
              [["2026-Q4", "", round(q_target, 2)]] + [["2026-Q4", r["name"], round(r["quota"] / 4.0, 2)] for r in reps],
              quirks)

    # Per-skill config JSONs (handles non-English picklists, renamed headers, non-calendar FYs)
    pf_cfg = {"fiscal_year_start_month": fy, "stage_order": open_stages}
    wl_cfg = {"fiscal_year_start_month": fy, "stage_order": open_stages}
    sc_cfg = {"fiscal_year_start_month": fy, "stage_order": open_stages}
    da_cfg = {}
    if pf_col_cfg:
        pf_cfg["columns"] = pf_col_cfg
        wl_cfg["columns"] = wl_col_cfg
        sc_cfg["columns"] = sc_col_cfg
        da_cfg["columns"] = da_col_cfg
    if "non_english_picklists" in quirks:
        sv = {"Gewonnen": "won", "Verloren": "lost"}
        sc_cfg["stage_values"] = sv
        da_cfg["stage_values"] = sv
        wl_cfg["reason_map"] = {
            "Preis": "Price", "Keine Entscheidung": "No decision", "Wettbewerb": "Competitor",
            "Kein Budget": "Budget", "Fehlende Funktion": "Product",
        }
    with open(os.path.join(pf_dir, "config.json"), "w", encoding="utf-8") as fh:
        json.dump(pf_cfg, fh, indent=2)
    with open(os.path.join(pf_dir, "wl_config.json"), "w", encoding="utf-8") as fh:
        json.dump(wl_cfg, fh, indent=2)
    with open(os.path.join(pf_dir, "sc_config.json"), "w", encoding="utf-8") as fh:
        json.dump(sc_cfg, fh, indent=2)

    # Data Audit inputs
    da_dir = os.path.join(cdir, "data-audit")
    os.makedirs(da_dir, exist_ok=True)
    write_csv(os.path.join(da_dir, "opportunities.csv"), opp_headers, opp_rows, quirks)
    write_csv(os.path.join(da_dir, "accounts.csv"),
              ["account_id", "account_name", "domain", "industry", "employees", "owner", "arr"],
              [[a["id"], a["name"], a["domain"], a["industry"], a["employees"], a["owner"], a["arr"]] for a in accts],
              quirks)
    contacts = []
    for idx, a in enumerate(accts[:min(len(accts), 120)]):
        contacts.append([f"CON-{idx+1:04d}", a["id"], f"Buyer {idx+1}", f"buyer{idx+1}@{a['domain']}", "VP Operations", a["owner"], fmt_date(AS_OF - dt.timedelta(days=20), quirks)])
    write_csv(os.path.join(da_dir, "contacts.csv"),
              ["contact_id", "account_id", "name", "email", "title", "owner", "last_activity_date"], contacts, quirks)
    write_csv(os.path.join(da_dir, "users.csv"),
              ["user_id", "name", "active", "role"],
              [[r["id"], r["name"], r["active"], "AE"] for r in reps], quirks)
    with open(os.path.join(da_dir, "config.json"), "w", encoding="utf-8") as fh:
        json.dump(da_cfg, fh, indent=2)

    # Renewals inputs (contracts + ARR movements)
    rn_dir = os.path.join(cdir, "renewals")
    os.makedirs(rn_dir, exist_ok=True)
    contracts = []
    movements = []
    n_con = min(len(accts), 40)
    for i in range(n_con):
        a = accts[i]
        cur = currencies[i % len(currencies)]
        start_d = dt.date(2025, 1, 1) + dt.timedelta(days=(i * 11) % 300)
        end_d = dt.date(start_d.year + 1, start_d.month, min(28, start_d.day))
        auto_r = "yes" if i % 2 == 0 else "no"
        notice_d = 90 if co["model"] in ("regulated_healthcare", "public_sector") else 60
        cap = 5 if co["model"] != "public_sector" else 0
        # Plant one missed notice window on i==0 when n_con >= 5
        if i == 0 and n_con >= 5:
            end_d = AS_OF + dt.timedelta(days=25)
            start_d = dt.date(end_d.year - 1, end_d.month, min(28, end_d.day))
            auto_r, notice_d = "yes", 60
        contracts.append([
            a["name"], f"CTR-{i+1:04d}", fmt_date(start_d, quirks), fmt_date(end_d, quirks),
            12, auto_r, notice_d, "calendar", fmt_amt(a["arr"], cur, quirks), cur, cap,
            fmt_amt(a["arr"] * (1.12 if i == 1 else 1.04), cur, quirks), a["owner"], "Active",
        ])
        for m_off in range(6):
            mo = dt.date(2026, 6 + m_off, 1).strftime("%Y-%m")
            ch = a["arr"] if (m_off == 4 and i == n_con - 1 and n_con >= 8 and "zero_lost_deals" not in quirks) else 0
            exp = round(a["arr"] * 0.15, 2) if (m_off == 3 and i % 5 == 0) else 0
            movements.append([a["name"], mo, a["arr"], 0, exp, 0, ch, cur])
    write_csv(os.path.join(rn_dir, "contracts.csv"),
              ["account", "contract_id", "start_date", "end_date", "term_months", "auto_renew",
               "notice_days", "notice_basis", "annual_value", "currency", "uplift_cap_pct",
               "renewal_quote", "owner", "status"], contracts, quirks)
    write_csv(os.path.join(rn_dir, "arr_movements.csv"),
              ["account", "month", "starting", "new", "expansion", "contraction", "churn", "currency"], movements, quirks)

    # Territories inputs
    tr_dir = os.path.join(cdir, "territories")
    os.makedirs(tr_dir, exist_ok=True)
    write_csv(os.path.join(tr_dir, "accounts.csv"),
              ["account_id", "account_name", "domain", "segment", "owner", "arr", "potential_arr", "employees"],
              [[a["id"], a["name"], a["domain"], a["segment"], a["owner"], a["arr"], round(a["arr"] * 1.4, 2), a["employees"]]
               for a in accts], quirks)
    write_csv(os.path.join(tr_dir, "reps.csv"),
              ["rep_id", "rep_name", "segment", "quota", "hire_date", "active"],
              [[r["id"], r["name"], r["segment"], r["quota"], r["hire_date"].isoformat(), "yes"] for r in reps], quirks)

    # Billing & Collections inputs
    bc_dir = os.path.join(cdir, "billing-collections")
    os.makedirs(bc_dir, exist_ok=True)
    invs = []
    for i in range(min(30, max(5, n_con))):
        a = accts[i % len(accts)]
        cur = currencies[i % len(currencies)]
        iss = AS_OF - dt.timedelta(days=10 + (i * 7) % 120)
        due = iss + dt.timedelta(days=90 if "slow_dso_90d" in quirks else 30)
        paid = "paid" if i % 4 != 0 else "open"
        invs.append([f"INV-{i+1:04d}", a["name"], f"CTR-{(i % n_con)+1:04d}", iss.isoformat(), due.isoformat(),
                     round(a["arr"] / 4.0, 2), cur, paid, a["owner"] if i != 0 else ""])
    write_csv(os.path.join(bc_dir, "invoices.csv"),
              ["invoice_id", "account", "contract_id", "invoice_date", "due_date", "amount", "currency", "status", "owner"],
              invs, quirks)

    # Quota & Capacity inputs
    qc_dir = os.path.join(cdir, "quota-capacity")
    os.makedirs(qc_dir, exist_ok=True)
    write_csv(os.path.join(qc_dir, "roster.csv"),
              ["rep_id", "name", "role", "segment", "hire_date", "quota_annual", "ote", "currency"],
              [[r["id"], r["name"], "AE", r["segment"], r["hire_date"].isoformat(), r["quota"], r["ote"], currencies[0]]
               for r in reps], quirks)
    won_opps = [o for o in opps if o["status"] == "won"]
    write_csv(os.path.join(qc_dir, "bookings.csv"),
              ["opportunity_id", "owner", "close_date", "amount", "currency", "type"],
              [[o["opportunity_id"], o["owner"], o["close_date"].isoformat(), o["amount"], currencies[0], o["type"]]
               for o in won_opps], quirks)

    # Complete Audit profile
    ca_dir = os.path.join(cdir, "complete-audit")
    os.makedirs(ca_dir, exist_ok=True)
    size_map = {"micro": "early-stage", "small": "smb", "mid": "mid-market", "large": "enterprise", "mega": "enterprise"}
    model_map = {
        "marketplace": "marketplace", "fintech_payments": "usage-based", "ai_token_usage": "usage-based",
        "hardware_subscription": "hybrid-pricing", "services_agency": "services-heavy",
        "channel_partner": "seat-subscription", "public_sector": "seat-subscription",
        "seasonal_edu": "seat-subscription", "manufacturing_dist": "transactional",
        "ai_outcome": "usage-based", "regulated_healthcare": "seat-subscription",
        "regulated_finserv": "seat-subscription", "regulated_biotech": "seat-subscription",
        "infrastructure": "hybrid-pricing", "seat_subscription": "seat-subscription",
        "multi_entity_mega": "hybrid-pricing", "plg_hybrid": "hybrid-pricing",
        "hybrid_seat_usage": "hybrid-pricing",
    }
    prof = {
        "company": co["name"],
        "segments": {
            "size": size_map.get(co["size"], "mid-market"),
            "motion": "partner-channel" if co["model"] == "channel_partner" else ("plg" if co["model"] == "plg_hybrid" else "inside-sales"),
            "model": model_map.get(co["model"], "seat-subscription"),
            "offering": "physical-product" if co["model"] in ("hardware_subscription", "manufacturing_dist") else (
                "professional-services" if co["model"] == "services_agency" else "software-platform"),
            "complexity": "complex-deal" if co["size"] in ("large", "mega") or co["model"] in ("regulated_healthcare", "public_sector") else "simple-deal",
            "data-sensitivity": "sensitive-data" if co["model"] in ("regulated_healthcare", "regulated_finserv", "regulated_biotech", "public_sector", "fintech_payments") else "low-data-sensitivity",
            "market-focus": "vertical-saas" if co["model"] in ("regulated_healthcare", "seasonal_edu", "regulated_finserv") else "horizontal-saas",
        },
    }
    with open(os.path.join(ca_dir, "profile.json"), "w", encoding="utf-8") as fh:
        json.dump(prof, fh, indent=2)

    return cdir


def check_json_clean(out_dir):
    errs = []
    for root, _dirs, files in os.walk(out_dir):
        for f in files:
            if not f.endswith(".json"):
                continue
            p = os.path.join(root, f)
            with open(p, encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
            try:
                json.loads(raw, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"bad JSON constant {c}")))
            except ValueError as e:
                errs.append(f"{f}: {e}")
    return errs


SUMMARIES = {"pipeline-forecast": "pipeline_summary.json", "win-loss": "win_loss_summary.json",
             "stage-conversion": "deal_journeys_summary.json"}
SMALL = {"five_deals_only", "zero_lost_deals", "zero_won_deals"}


def quarter_end(month_start, months):
    m = month_start.month - 1 + months
    return dt.date(month_start.year + m // 12, m % 12 + 1, 1) - dt.timedelta(days=1)


def check_against_truth(skill, summary, truth, fy_start):
    """What the skill's summary gets wrong about the deals the generator wrote, as a list of sentences."""
    errs = []

    def same(what, got, want):
        if got != want:
            errs.append(f"{what}: the skill says {got}, the file has {want}")

    deals = truth["deals"]
    n = {s: sum(d["status"] == s for d in deals) for s in ("won", "lost", "open")}
    if skill == "stage-conversion":
        got = summary["deals"]
        same("open deals", got["open"], n["open"])
        same("all deals", got["in_scope"] + got["closed_outside_window"], len(deals))
        return errs
    # the last four complete fiscal quarters before the as-of date
    this_q = dt.date(AS_OF.year, AS_OF.month, 1)
    while (this_q.month - fy_start) % 3:
        this_q = (this_q - dt.timedelta(days=1)).replace(day=1)
    start, end = this_q.replace(year=this_q.year - 1).isoformat(), this_q.isoformat()
    closed = [d["status"] for d in deals if d["status"] != "open" and start <= d["close"] < end]
    rate = summary["win_rate"]
    same("won in the window", rate["won"], closed.count("won"))
    same("lost in the window", rate["lost"] + (rate["no_decision"] or 0), closed.count("lost"))
    if SMALL & set(truth["quirks"]):
        same("win rate marked as a small sample", rate["used_small_sample"], True)
    if skill == "pipeline-forecast" and len({d["currency"] for d in deals}) == 1:
        last = quarter_end(this_q, 3).isoformat()
        same("open pipeline this quarter", round(summary["coverage"]["current"]["open_pipeline"], 2),
             round(sum(d["amount"] for d in deals if d["status"] == "open" and d["close"] <= last), 2))
    return errs


def company_jobs(co, cdir):
    """[(skill, command)] for one company."""
    slug = co["slug"]
    fy = str(co["fy_start_month"])
    as_of = AS_OF.isoformat()
    pf_dir = os.path.join(cdir, "pipeline-forecast")
    da_dir = os.path.join(cdir, "data-audit")
    rn_dir = os.path.join(cdir, "renewals")
    tr_dir = os.path.join(cdir, "territories")
    bc_dir = os.path.join(cdir, "billing-collections")
    qc_dir = os.path.join(cdir, "quota-capacity")
    ca_dir = os.path.join(cdir, "complete-audit")

    jobs = [
        ("pipeline-forecast", [
            sys.executable, os.path.join(SKILLS, "revops-pipeline-health-forecast/scripts/pipeline_forecast.py"),
            "--opportunities", os.path.join(pf_dir, "opportunities.csv"),
            "--stage-history", os.path.join(pf_dir, "stage_history.csv"),
            "--targets", os.path.join(pf_dir, "targets.csv"),
            "--config", os.path.join(pf_dir, "config.json"),
            "--fiscal-year-start", fy, "--as-of", as_of,
        ]),
        ("win-loss", [
            sys.executable, os.path.join(SKILLS, "revops-win-loss/scripts/win_loss.py"),
            "--opportunities", os.path.join(pf_dir, "opportunities.csv"),
            "--stage-history", os.path.join(pf_dir, "stage_history.csv"),
            "--config", os.path.join(pf_dir, "wl_config.json"),
            "--as-of", as_of,
        ]),
        ("stage-conversion", [
            sys.executable, os.path.join(SKILLS, "revops-stage-conversion/scripts/deal_journeys.py"),
            "--opportunities", os.path.join(pf_dir, "opportunities.csv"),
            "--stage-history", os.path.join(pf_dir, "stage_history.csv"),
            "--config", os.path.join(pf_dir, "sc_config.json"),
            "--as-of", as_of,
        ]),
        ("data-audit", [
            sys.executable, os.path.join(SKILLS, "revops-crm-data-audit/scripts/data_audit.py"),
            "--opportunities", os.path.join(da_dir, "opportunities.csv"),
            "--accounts", os.path.join(da_dir, "accounts.csv"),
            "--contacts", os.path.join(da_dir, "contacts.csv"),
            "--users", os.path.join(da_dir, "users.csv"),
            "--config", os.path.join(da_dir, "config.json"),
            "--as-of", as_of,
        ]),
        ("renewals", [
            sys.executable, os.path.join(SKILLS, "revops-renewals/scripts/renewals.py"),
            "--contracts", os.path.join(rn_dir, "contracts.csv"),
            "--arr-movements", os.path.join(rn_dir, "arr_movements.csv"),
            "--as-of", as_of,
        ]),
        ("territories", [
            sys.executable, os.path.join(SKILLS, "revops-territories/scripts/territories.py"),
            "--accounts", os.path.join(tr_dir, "accounts.csv"),
            "--reps", os.path.join(tr_dir, "reps.csv"),
            "--as-of", as_of,
        ]),
        ("billing-collections", [
            sys.executable, os.path.join(SKILLS, "revops-billing-collections/scripts/billing_collections.py"),
            "--invoices", os.path.join(bc_dir, "invoices.csv"),
            "--as-of", as_of,
        ]),
        ("quota-capacity", [
            sys.executable, os.path.join(SKILLS, "revops-quota-capacity/scripts/quota_capacity.py"),
            "--roster", os.path.join(qc_dir, "roster.csv"),
            "--bookings", os.path.join(qc_dir, "bookings.csv"),
            "--as-of", as_of,
        ]),
        ("complete-audit-plan", [
            sys.executable, os.path.join(SKILLS, "revops-complete-audit/scripts/run_audit.py"),
            "--profile", os.path.join(ca_dir, "profile.json"),
            "--plan", "--as-of", as_of,
        ]),
    ]

    return jobs


def run_job(co, skill, cmd, cdir, out_root):
    out = os.path.join(out_root, "out", co["slug"], skill)
    os.makedirs(out, exist_ok=True)
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd + ["--out", out], capture_output=True, text=True, timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return {"ok": False, "exit_code": -1, "traceback": False, "json_errors": [], "wrong": [],
                "seconds": float(TIMEOUT_S), "stderr_tail": "TIMEOUT", "stdout_tail": ""}
    tb = bool(TRACEBACK_RE.search(p.stderr or ""))
    nan_errs = check_json_clean(out) if p.returncode == 0 else []
    wrong = []
    if p.returncode == 0 and skill in SUMMARIES:
        with open(os.path.join(out, SUMMARIES[skill]), encoding="utf-8") as fh:
            summary = json.load(fh)
        with open(os.path.join(cdir, "truth.json"), encoding="utf-8") as fh:
            wrong = check_against_truth(skill, summary, json.load(fh), co["fy_start_month"])
    ok = p.returncode == 0 and not tb and not nan_errs and not wrong
    return {"ok": ok, "exit_code": p.returncode, "traceback": tb, "json_errors": nan_errs, "wrong": wrong,
            "seconds": round(time.perf_counter() - t0, 2),
            "stderr_tail": (p.stderr or "")[-400:] if not ok else "",
            "stdout_tail": (p.stdout or "")[-300:] if not ok else ""}


def why(f):
    return "; ".join(f["wrong"] + f["json_errors"]) or f["stderr"] or f["stdout"]


def save(path, report):
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    os.replace(path + ".tmp", path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--work", required=True, help="Output directory for generated outlier data & runs")
    ap.add_argument("--slugs", default=None, help="Optional comma-separated subset of slugs")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1), help="Commands to run at once (default 4)")
    args = ap.parse_args(argv)

    with open(os.path.join(HERE, "roster.json"), encoding="utf-8") as fh:
        roster = json.load(fh)
    want = set(args.slugs.split(",")) if args.slugs else None
    cos = [c for c in roster["companies"] if not want or c["slug"] in want]
    missing = sorted((want or set()) - {c["slug"] for c in cos})
    if missing:
        ap.error(f"not in roster.json: {', '.join(missing)}")

    report = {"companies": len(cos), "total_runs": 0, "passed": 0, "failed": 0, "failures": [], "by_company": {}}
    os.makedirs(args.work, exist_ok=True)
    results_path = os.path.join(args.work, "outlier_results.json")
    # the biggest company first, so one long command isn't left running alone at the end
    todo = []
    for co in sorted(cos, key=lambda c: -c["deals"]):
        cdir = generate_company(co, args.work)
        todo += [(co, skill, cmd, cdir) for skill, cmd in company_jobs(co, cdir)]
    done = {co["slug"]: {} for co in cos}
    with cf.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        running = {pool.submit(run_job, co, skill, cmd, cdir, args.work): (co["slug"], skill)
                   for co, skill, cmd, cdir in todo}
        for fut in cf.as_completed(running):
            slug, skill = running[fut]
            done[slug][skill] = fut.result()
            save(results_path, {"complete": False, "by_company": done})   # a stopped run keeps what it has
    for co in cos:
        res = {skill: done[co["slug"]][skill] for c, skill, _, _ in todo if c is co}
        report["by_company"][co["slug"]] = {"category": co["category"], "model": co["model"], "quirks": co["quirks"], "skills": res}
        for sk, r in res.items():
            report["total_runs"] += 1
            if r["ok"]:
                report["passed"] += 1
            else:
                report["failed"] += 1
                report["failures"].append({
                    "slug": co["slug"], "model": co["model"], "quirks": co["quirks"], "skill": sk,
                    "exit_code": r["exit_code"], "traceback": r["traceback"],
                    "json_errors": r["json_errors"], "wrong": r["wrong"], "stderr": r["stderr_tail"], "stdout": r["stdout_tail"],
                })

    save(results_path, {"complete": True, **report})

    lines = [
        "# Outlier company results",
        "",
        f"Companies: **{report['companies']}** | Skill runs: **{report['passed']}/{report['total_runs']} passed** | Failures: **{report['failed']}**",
        "",
        "| Company | Category | Model | Quirks | Passed |",
        "|---|---|---|---|---|",
    ]
    for slug, info in report["by_company"].items():
        ok_n = sum(1 for r in info["skills"].values() if r["ok"])
        tot_n = len(info["skills"])
        lines.append(f"| {slug} | {info['category']} | {info['model']} | {', '.join(info['quirks'])} | {ok_n}/{tot_n} |")
    if report["failures"]:
        lines += ["", "## Failures", ""]
        for f in report["failures"]:
            lines.append(f"- **{f['slug']} / {f['skill']}** (exit {f['exit_code']}, tb={f['traceback']}): `{why(f)[:220]}`")
    with open(os.path.join(args.work, "OUTLIER_REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(json.dumps({
        "ok": report["failed"] == 0,
        "companies": report["companies"],
        "passed": report["passed"],
        "total_runs": report["total_runs"],
        "failed": report["failed"],
        "failures": [{"slug": f["slug"], "skill": f["skill"], "exit": f["exit_code"],
                      "msg": why(f)[:220]} for f in report["failures"][:20]],
    }, indent=2))
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
